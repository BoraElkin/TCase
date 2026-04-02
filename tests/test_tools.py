"""Tests for aviation operations tools and database layer."""

import os
import sys
import pytest

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import create_tables, get_connection, DB_PATH
from database.seed_data import seed
from tools import flight_status, passenger_complaints, ticket_cancellation
from tools import weather_api, maintenance_logs, crew_assignments, cross_analysis


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Seed the database once for all tests."""
    seed()
    yield
    # Cleanup
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)


class TestDatabase:
    def test_tables_exist(self):
        conn = get_connection()
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        assert "flights" in tables
        assert "passenger_complaints" in tables
        assert "ticket_cancellations" in tables
        assert "weather_reports" in tables
        assert "maintenance_logs" in tables
        assert "crew_assignments" in tables

    def test_flights_have_data(self):
        conn = get_connection()
        cursor = conn.execute("SELECT COUNT(*) FROM flights")
        count = cursor.fetchone()[0]
        conn.close()
        assert count > 100  # seed generates ~150+ flights

    def test_indexes_exist(self):
        conn = get_connection()
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'"
        )
        indexes = [row[0] for row in cursor.fetchall()]
        conn.close()
        assert len(indexes) >= 10  # we create 17 indexes


class TestFlightStatus:
    def test_query_all(self):
        result = flight_status.query()
        assert "flights" in result
        assert "summary" in result
        assert result["summary"]["total_flights"] > 0

    def test_query_by_status(self):
        result = flight_status.query(status="delayed")
        assert result["summary"]["delayed_count"] == result["summary"]["total_flights"]

    def test_query_by_origin(self):
        result = flight_status.query(origin="IST")
        for flight in result["flights"]:
            assert flight["origin"] == "IST"

    def test_query_by_delay_reason(self):
        result = flight_status.query(delay_reason="weather")
        for flight in result["flights"]:
            assert flight["delay_reason"] == "weather"

    def test_max_50_results(self):
        result = flight_status.query()
        assert len(result["flights"]) <= 50


class TestPassengerComplaints:
    def test_query_all(self):
        result = passenger_complaints.query()
        assert "complaints" in result
        assert "summary" in result
        assert result["summary"]["total_complaints"] > 0

    def test_query_by_category(self):
        result = passenger_complaints.query(category="delay")
        for complaint in result["complaints"]:
            assert complaint["category"] == "delay"

    def test_query_by_status(self):
        result = passenger_complaints.query(status="open")
        for complaint in result["complaints"]:
            assert complaint["status"] == "open"

    def test_summary_breakdown(self):
        result = passenger_complaints.query()
        summary = result["summary"]
        assert "by_category" in summary
        assert "by_status" in summary
        assert "by_priority" in summary


class TestTicketCancellation:
    def test_query_all(self):
        result = ticket_cancellation.query()
        assert "cancellations" in result
        assert result["summary"]["total_cancellations"] > 0

    def test_query_by_reason(self):
        result = ticket_cancellation.query(cancel_reason="weather")
        for cancel in result["cancellations"]:
            assert cancel["cancel_reason"] == "weather"

    def test_refund_stats(self):
        result = ticket_cancellation.query()
        assert "total_refund_amount_try" in result["summary"]
        assert result["summary"]["total_refund_amount_try"] > 0


class TestWeatherAPI:
    def test_query_all(self):
        result = weather_api.query()
        assert "reports" in result
        assert result["summary"]["total_reports"] > 0

    def test_query_disruptive_only(self):
        result = weather_api.query(disruptive_only=True)
        for report in result["reports"]:
            assert report["is_disruptive"] == 1

    def test_query_by_airport(self):
        result = weather_api.query(airport_code="IST")
        for report in result["reports"]:
            assert report["airport_code"] == "IST"


class TestMaintenanceLogs:
    def test_query_all(self):
        result = maintenance_logs.query()
        assert "logs" in result
        assert result["summary"]["total_logs"] > 0

    def test_query_by_type(self):
        result = maintenance_logs.query(maintenance_type="scheduled")
        for log in result["logs"]:
            assert log["maintenance_type"] == "scheduled"


class TestCrewAssignments:
    def test_query_all(self):
        result = crew_assignments.query()
        assert "assignments" in result
        assert result["summary"]["total_assignments"] > 0

    def test_query_by_role(self):
        result = crew_assignments.query(role="captain")
        for assignment in result["assignments"]:
            assert assignment["role"] == "captain"


class TestCrossAnalysis:
    def test_delayed_flights_complaints(self):
        result = cross_analysis.query(analysis_type="delayed_flights_complaints")
        assert result["analysis"] == "delayed_flights_complaints"
        assert "summary" in result
        assert "total_delayed_flights" in result["summary"]

    def test_weather_impact(self):
        result = cross_analysis.query(analysis_type="weather_impact_analysis")
        assert result["analysis"] == "weather_impact_analysis"
        assert "total_weather_delayed_flights" in result["summary"]

    def test_cancellation_complaint_correlation(self):
        result = cross_analysis.query(analysis_type="cancellation_complaint_correlation")
        assert "total_cancelled_flights" in result["summary"]

    def test_crew_issue_impact(self):
        result = cross_analysis.query(analysis_type="crew_issue_impact")
        assert "flights_with_crew_issues" in result["summary"]

    def test_maintenance_delay_correlation(self):
        result = cross_analysis.query(analysis_type="maintenance_delay_correlation")
        assert "total_affected_flights" in result["summary"]

    def test_unknown_analysis_type(self):
        result = cross_analysis.query(analysis_type="nonexistent")
        assert "error" in result


class TestToolRegistry:
    def test_tool_definitions(self):
        from agent.tool_registry import TOOLS
        assert len(TOOLS) == 7
        tool_names = [t["name"] for t in TOOLS]
        assert "get_flight_status" in tool_names
        assert "get_passenger_complaints" in tool_names
        assert "get_ticket_cancellations" in tool_names
        assert "get_weather_reports" in tool_names
        assert "get_maintenance_logs" in tool_names
        assert "get_crew_assignments" in tool_names
        assert "run_cross_analysis" in tool_names

    def test_tools_have_required_fields(self):
        from agent.tool_registry import TOOLS
        for tool in TOOLS:
            assert "name" in tool
            assert "description" in tool
            assert "input_schema" in tool
            assert "properties" in tool["input_schema"]
