"""Tool definitions for Claude API tool use."""

TOOLS = [
    {
        "name": "get_flight_status",
        "description": "Uçuş durumu raporunu sorgular. Belirli uçuş numarası, tarih aralığı, gecikme nedeni, havalimanı veya uçak tipine göre filtreleme yapabilir.",
        "input_schema": {
            "type": "object",
            "properties": {
                "flight_number": {"type": "string", "description": "Belirli uçuş numarası (örn: TK-1234)"},
                "origin": {"type": "string", "description": "Kalkış havalimanı IATA kodu (örn: IST)"},
                "destination": {"type": "string", "description": "Varış havalimanı IATA kodu"},
                "date_from": {"type": "string", "description": "Başlangıç tarihi (YYYY-MM-DD)"},
                "date_to": {"type": "string", "description": "Bitiş tarihi (YYYY-MM-DD)"},
                "delay_reason": {
                    "type": "string",
                    "enum": ["weather", "technical", "crew", "air_traffic", "operational"],
                    "description": "Gecikme nedeni filtresi",
                },
                "status": {
                    "type": "string",
                    "enum": ["completed", "cancelled", "delayed", "on_time"],
                    "description": "Uçuş durumu filtresi",
                },
                "min_delay_minutes": {"type": "integer", "description": "Minimum gecikme süresi (dakika)"},
                "aircraft_type": {"type": "string", "description": "Uçak tipi filtresi (örn: A321)"},
            },
            "required": [],
        },
    },
    {
        "name": "get_passenger_complaints",
        "description": "Yolcu şikayetlerini sorgular. Kategori, uçuş numarası, tarih aralığı, öncelik veya duruma göre filtreleme yapabilir.",
        "input_schema": {
            "type": "object",
            "properties": {
                "flight_number": {"type": "string", "description": "Belirli uçuş numarasına ait şikayetler"},
                "flight_numbers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Birden fazla uçuş numarasına ait şikayetler",
                },
                "category": {
                    "type": "string",
                    "enum": ["baggage", "delay", "service", "food", "seat", "cancellation"],
                    "description": "Şikayet kategorisi",
                },
                "status": {
                    "type": "string",
                    "enum": ["open", "in_progress", "resolved", "closed"],
                    "description": "Şikayet durumu",
                },
                "priority": {
                    "type": "string",
                    "enum": ["low", "medium", "high", "critical"],
                    "description": "Öncelik seviyesi",
                },
                "date_from": {"type": "string", "description": "Başlangıç tarihi (YYYY-MM-DD)"},
                "date_to": {"type": "string", "description": "Bitiş tarihi (YYYY-MM-DD)"},
                "customer_id": {"type": "string", "description": "Müşteri ID'si"},
            },
            "required": [],
        },
    },
    {
        "name": "get_ticket_cancellations",
        "description": "Bilet iptal ve iade bilgilerini sorgular. İptal nedeni, iade durumu, uçuş numarası veya tarih aralığına göre filtreleme yapabilir.",
        "input_schema": {
            "type": "object",
            "properties": {
                "flight_number": {"type": "string", "description": "Belirli uçuş numarasına ait iptaller"},
                "flight_numbers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Birden fazla uçuş numarasına ait iptaller",
                },
                "cancel_reason": {
                    "type": "string",
                    "enum": ["weather", "personal", "schedule_change", "medical", "price"],
                    "description": "İptal nedeni",
                },
                "refund_status": {
                    "type": "string",
                    "enum": ["pending", "approved", "rejected", "completed"],
                    "description": "İade durumu",
                },
                "date_from": {"type": "string", "description": "Başlangıç tarihi (YYYY-MM-DD)"},
                "date_to": {"type": "string", "description": "Bitiş tarihi (YYYY-MM-DD)"},
                "customer_id": {"type": "string", "description": "Müşteri ID'si"},
            },
            "required": [],
        },
    },
    {
        "name": "get_weather_reports",
        "description": "Havalimanları için hava durumu raporlarını sorgular. Belirli havalimanı, tarih aralığı veya operasyonu etkileyen koşullara göre filtreleme yapabilir.",
        "input_schema": {
            "type": "object",
            "properties": {
                "airport_code": {"type": "string", "description": "IATA havalimanı kodu (örn: IST)"},
                "date_from": {"type": "string", "description": "Başlangıç tarihi (YYYY-MM-DD)"},
                "date_to": {"type": "string", "description": "Bitiş tarihi (YYYY-MM-DD)"},
                "condition": {
                    "type": "string",
                    "enum": ["clear", "rain", "snow", "fog", "storm", "thunderstorm"],
                    "description": "Hava koşulu filtresi",
                },
                "disruptive_only": {"type": "boolean", "description": "Sadece operasyonu etkileyen hava koşulları"},
            },
            "required": [],
        },
    },
    {
        "name": "get_maintenance_logs",
        "description": "Uçak bakım kayıtlarını sorgular. Uçak tipi, bakım türü, tarih aralığı veya etkilenen uçuşlara göre filtreleme yapabilir.",
        "input_schema": {
            "type": "object",
            "properties": {
                "aircraft_reg": {"type": "string", "description": "Uçak tescil numarası (örn: TC-JRA)"},
                "aircraft_type": {"type": "string", "description": "Uçak tipi (örn: A321)"},
                "maintenance_type": {
                    "type": "string",
                    "enum": ["scheduled", "unscheduled", "aog"],
                    "description": "Bakım türü",
                },
                "date_from": {"type": "string", "description": "Başlangıç tarihi (YYYY-MM-DD)"},
                "date_to": {"type": "string", "description": "Bitiş tarihi (YYYY-MM-DD)"},
                "status": {
                    "type": "string",
                    "enum": ["completed", "in_progress", "pending"],
                    "description": "Bakım durumu",
                },
                "flight_number": {"type": "string", "description": "Etkilenen uçuş numarası"},
            },
            "required": [],
        },
    },
    {
        "name": "get_crew_assignments",
        "description": "Ekip atama bilgilerini sorgular. Uçuş numarası, ekip rolü, durum veya belirli ekip üyesine göre filtreleme yapabilir.",
        "input_schema": {
            "type": "object",
            "properties": {
                "flight_number": {"type": "string", "description": "Uçuş numarası"},
                "crew_member_id": {"type": "string", "description": "Ekip üyesi ID'si"},
                "role": {
                    "type": "string",
                    "enum": ["captain", "first_officer", "cabin_chief", "cabin_crew"],
                    "description": "Ekip rolü",
                },
                "status": {
                    "type": "string",
                    "enum": ["assigned", "standby", "sick", "replaced"],
                    "description": "Atama durumu",
                },
            },
            "required": [],
        },
    },
    {
        "name": "run_cross_analysis",
        "description": "Birden fazla raporu birleştirerek çapraz analiz yapar. Örneğin, geciken uçuşlara ait şikayetleri ve bu yolcuların iade oranlarını birlikte analiz edebilir.",
        "input_schema": {
            "type": "object",
            "properties": {
                "analysis_type": {
                    "type": "string",
                    "enum": [
                        "delayed_flights_complaints",
                        "weather_impact_analysis",
                        "cancellation_complaint_correlation",
                        "crew_issue_impact",
                        "maintenance_delay_correlation",
                    ],
                    "description": "Analiz tipi",
                },
                "date_from": {"type": "string", "description": "Başlangıç tarihi (YYYY-MM-DD)"},
                "date_to": {"type": "string", "description": "Bitiş tarihi (YYYY-MM-DD)"},
                "filters": {
                    "type": "object",
                    "description": "Ek filtreler (analiz tipine göre değişir)",
                    "properties": {
                        "min_delay_minutes": {"type": "integer"},
                        "category": {"type": "string"},
                        "airport_code": {"type": "string"},
                    },
                },
            },
            "required": ["analysis_type"],
        },
    },
]
