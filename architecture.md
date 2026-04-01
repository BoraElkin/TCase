# Mimari Dokümantasyon - Agentic AI Havacılık Operasyonları

## Genel Bakış

Bu sistem, Turkish Technology Akıllı Otomasyon Müdürlüğü için geliştirilmiş bir Agentic AI sistemidir. Kullanıcılar havacılık operasyonları hakkında Türkçe doğal dilde soru sorar; sistem otomatik olarak gerekli veri kaynaklarını belirler, sorgular ve sentezlenmiş yanıtlar üretir.

## Mimari Katmanlar

### 1. Kullanıcı Arayüzü Katmanı
- **Streamlit Chat UI** (`ui/app.py`): Sohbet tabanlı kullanıcı arayüzü
- **FastAPI REST API** (`api/main.py`): Programatik erişim için REST endpoint'leri

### 2. Agent Katmanı
- **Orchestrator** (`agent/orchestrator.py`): Claude API ile agentic döngüyü yönetir
- **System Prompt** (`agent/prompts.py`): Türkçe sistem prompt'u
- **Tool Registry** (`agent/tool_registry.py`): Araç tanımları (Claude tool use formatında)

### 3. Tool Katmanı
7 adet araç, SQLite veritabanını sorgular:
- `get_flight_status`: Uçuş durumu ve gecikme bilgileri
- `get_passenger_complaints`: Yolcu şikayetleri
- `get_ticket_cancellations`: Bilet iptal ve iade bilgileri
- `get_weather_reports`: Havalimanı hava durumu raporları
- `get_maintenance_logs`: Uçak bakım kayıtları
- `get_crew_assignments`: Ekip atama bilgileri
- `run_cross_analysis`: Çapraz tablo analizi

### 4. Veri Katmanı
- **SQLite** (`database/aviation.db`): 6 tablo, 150+ uçuş, 200+ şikayet, 100+ iptal kaydı

## İşlem Akışı

```
1. Kullanıcı Girdisi → Doğal dilde Türkçe soru
2. FastAPI → /query endpoint'ine POST request
3. Orchestrator → System prompt + kullanıcı sorusu ile Claude API'ye istek
4. Claude Analizi → Soru analiz edilir, gerekli araçlar belirlenir
5. Tool Çağrısı → Claude tool_use ile araç seçer (örn: get_flight_status)
6. Tool Yürütme → Python fonksiyonu SQLite'ı sorgular, sonuç döner
7. Sonuç İletimi → Tool sonucu Claude'a geri gönderilir
8. Döngü → Claude ek araç çağrısı yapar veya yanıt üretir
9. Sentez → Claude tüm verileri birleştirip Türkçe yanıt oluşturur
10. Çıktı → JSON response (yanıt + kullanılan araçlar + adımlar)
```

## Agentic Döngü Detayları

Sistem, Claude'un `stop_reason` alanına göre çalışır:
- `tool_use`: Claude araç çağrısı yapmak istiyor → araç yürütülür, sonuç geri gönderilir
- `end_turn`: Claude yanıtını tamamladı → son metin kullanıcıya döndürülür

Claude her turda:
- Birden fazla aracı aynı anda çağırabilir (paralel tool use)
- Bir önceki araç sonucuna göre yeni araç çağrısı yapabilir (zincirleme)
- Topladığı verileri sentezleyip Türkçe yanıt üretebilir

Maksimum iterasyon limiti: **10** (sonsuz döngü koruması)

## Teknoloji Yığını

| Bileşen | Teknoloji |
|---------|-----------|
| LLM | Claude (Anthropic API) |
| Backend | FastAPI + Uvicorn |
| Frontend | Streamlit |
| Veritabanı | SQLite |
| Dil | Python 3.10+ |

## API Endpoint'leri

| Method | Endpoint | Açıklama |
|--------|----------|----------|
| POST | `/query` | Doğal dilde soru gönder, AI yanıtı al |
| GET | `/health` | Sistem sağlık kontrolü |
| GET | `/tools` | Mevcut araç listesi |

## Güvenlik Notları

- Tüm SQLite sorguları parametreli (SQL injection koruması)
- Her araç çağrısı en fazla 50 satır döndürür
- Araç hataları Claude'a iletilir, sistem çökmez
- `ensure_ascii=False` ile Türkçe karakter desteği
