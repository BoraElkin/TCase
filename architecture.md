# Mimari Dokümantasyon - Havacılık Operasyonları Dinamik Raporlama Sistemi

## 1. Genel Bakış

Bu sistem, Turkish Technology Akıllı Otomasyon Müdürlüğü için geliştirilmiş bir **Agentic AI** sistemidir. Farklı operasyonel ekipler, havacılık operasyonlarına dair sorularını doğal dilde (Türkçe) sorar; sistem hangi veri kaynaklarının sorgulanması gerektiğini otomatik olarak belirler, gerekli araçları sırasıyla çağırır ve sonuçları sentezleyerek kullanıcıya sunar.

**Temel Fark:** Geleneksel chatbot'lardan farklı olarak, bu sistem tek bir API çağrısıyla sınırlı değildir. Bir soruyu yanıtlamak için birden fazla aracı zincirleme olarak çağırabilir, ara sonuçları değerlendirebilir ve dinamik olarak hangi adımın atılacağına karar verebilir.

---

## 2. Mimari Katmanlar

```
+--------------------------------------------------+
|            Kullanıcı Arayüzü Katmanı              |
|   Streamlit Chat UI  |  FastAPI REST API          |
+--------------------------------------------------+
                        |
+--------------------------------------------------+
|              Agent Katmanı (Orchestrator)          |
|   System Prompt  |  Claude API  |  Tool Registry  |
+--------------------------------------------------+
                        |
+--------------------------------------------------+
|                  Tool Katmanı                      |
|  7 araç: flights, complaints, cancellations,      |
|  weather, maintenance, crew, cross_analysis        |
+--------------------------------------------------+
                        |
+--------------------------------------------------+
|                  Veri Katmanı                       |
|              SQLite (aviation.db)                   |
|  6 tablo, 2000+ kayıt                              |
+--------------------------------------------------+
```

### 2.1 Kullanıcı Arayüzü Katmanı
- **Streamlit Chat UI** (`ui/app.py`): Sohbet tabanlı arayüz. Kullanıcı doğal dilde soru yazar, yanıt ve araç çağrı detayları görüntülenir.
- **FastAPI REST API** (`api/main.py`): Programatik erişim. `POST /query` endpoint'i üzerinden dış sistemler entegre edilebilir.

### 2.2 Agent Katmanı
- **Orchestrator** (`agent/orchestrator.py`): Agentic döngüyü yönetir. Claude API'ye istek gönderir, tool_use yanıtlarını yakalar, araçları yürütür, sonuçları geri gönderir.
- **System Prompt** (`agent/prompts.py`): Claude'a rolünü, araçlarını ve çalışma prensiplerini tanımlayan Türkçe prompt. Bugünün tarihini dinamik olarak içerir.
- **Tool Registry** (`agent/tool_registry.py`): 7 aracın Claude API formatındaki şema tanımları.

### 2.3 Tool Katmanı
Her araç bağımsız bir Python modülüdür. SQLite'ı parametreli sorgularla sorgular ve hem ham veri hem özet istatistik döndürür.

| Araç | Modül | Açıklama |
|------|-------|----------|
| `get_flight_status` | `tools/flight_status.py` | Uçuş durumu, gecikme, rota bilgileri |
| `get_passenger_complaints` | `tools/passenger_complaints.py` | Yolcu şikayetleri, kategori, öncelik |
| `get_ticket_cancellations` | `tools/ticket_cancellation.py` | Bilet iptalleri, iade durumu, tutarlar |
| `get_weather_reports` | `tools/weather_api.py` | Havalimanı hava durumu raporları |
| `get_maintenance_logs` | `tools/maintenance_logs.py` | Uçak bakım kayıtları |
| `get_crew_assignments` | `tools/crew_assignments.py` | Ekip atamaları, değişiklikler |
| `run_cross_analysis` | `tools/cross_analysis.py` | Çapraz tablo analizi (JOIN sorgular) |

### 2.4 Veri Katmanı
- **SQLite** (`database/aviation.db`): 6 tablo, ilişkisel yapı (FK ile bağlı)
- **Seed Data** (`database/seed_data.py`): Gerçekçi Türkçe mock veri üretimi

---

## 3. Tool Tanımları ve Sıralama

### 3.1 Tool Seçim Mekanizması

Araç seçimi tamamen Claude tarafından yapılır. Sistem prompt'unda araçların açıklamaları ve kullanım senaryoları tanımlıdır. Claude, kullanıcının sorusunu analiz ederek:

1. Hangi araçların gerekli olduğunu belirler
2. Araçları hangi sırada çağıracağına karar verir
3. Bir aracın sonucuna göre sonraki aracın parametrelerini oluşturur

### 3.2 Tool Sıralama Örnekleri

**Basit sorgu (tek araç):**
```
Kullanıcı: "Geciken uçuşları listele"
  -> get_flight_status(status="delayed")
  -> Yanıt
```

**Zincirleme sorgu (ardışık araçlar):**
```
Kullanıcı: "Hava durumu nedeniyle geciken uçuşlara gelen şikayetler"
  -> get_flight_status(delay_reason="weather")
  -> get_passenger_complaints(flight_numbers=[sonuçtan gelen uçuş numaraları])
  -> Yanıt (sentezlenmiş)
```

**Çok kaynaklı sorgu (paralel + ardışık):**
```
Kullanıcı: "Kötü hava koşullarının uçuşlara etkisi ve şikayet oranı"
  -> get_weather_reports(disruptive_only=true)
  -> get_flight_status(delay_reason="weather")
  -> get_passenger_complaints(flight_numbers=[...])
  -> get_ticket_cancellations(flight_numbers=[...])
  -> Yanıt (çapraz analiz)
```

### 3.3 Tool Şema Formatları

Araç şemaları iki formatta mevcuttur:
- **JSON**: `tool_schemas.json` - Claude API ile doğrudan uyumlu
- **YAML**: `tool_schemas.yaml` - Okunabilirlik ve dokümantasyon için

---

## 4. Ara Veri ve State Yönetimi

### 4.1 Conversation State (messages dizisi)

Agentic döngünün temel state mekanizması, Claude API'nin `messages` dizisidir. Bu dizi, konuşmanın tüm geçmişini tutar:

```
messages = [
    {"role": "user", "content": "Kullanıcının sorusu"},
    {"role": "assistant", "content": [TextBlock, ToolUseBlock, ToolUseBlock]},
    {"role": "user", "content": [ToolResultBlock, ToolResultBlock]},
    {"role": "assistant", "content": [TextBlock, ToolUseBlock]},
    {"role": "user", "content": [ToolResultBlock]},
    {"role": "assistant", "content": [TextBlock]}  # Son yanıt
]
```

Her iterasyonda:
1. Claude'un yanıtı (araç çağrısı veya metin) `assistant` mesajı olarak eklenir
2. Araç sonuçları `user` rolünde `tool_result` olarak eklenir
3. Claude, tüm geçmişi görerek bir sonraki adıma karar verir

### 4.2 Ara Veri Akışı

Araçlar arasındaki veri aktarımı Claude'un bağlam penceresi üzerinden gerçekleşir:

```
Adım 1: get_flight_status(delay_reason="weather")
  -> Sonuç: [TK-1045, TK-1089, TK-1123, ...]  (JSON olarak messages'a eklenir)

Adım 2: Claude, Adım 1'in sonucundaki uçuş numaralarını okur
  -> get_passenger_complaints(flight_numbers=["TK-1045", "TK-1089", "TK-1123"])
  -> Sonuç: şikayet listesi (yine messages'a eklenir)

Adım 3: Claude, her iki sonucu birlikte değerlendirerek Türkçe yanıt üretir
```

### 4.3 Execution Trace

Her araç çağrısı `execution_steps` listesinde kaydedilir:
```python
{
    "iteration": 1,          # Hangi döngü iterasyonunda
    "tool": "get_flight_status",  # Hangi araç
    "input": {...},          # Gönderilen parametreler
    "output_summary": "..."  # Sonucun özeti
}
```

Bu trace, Streamlit UI'da "Araç Çağrı Detayları" bölümünde görüntülenir ve sistemin şeffaflığını sağlar.

### 4.4 State Sınırları

- **Maksimum iterasyon:** 10 (sonsuz döngü koruması)
- **Araç başına maksimum sonuç:** 50 satır (bağlam penceresi koruması)
- **State kalıcılığı:** Her sorgu bağımsızdır; önceki sorguların state'i taşınmaz

---

## 5. Prompt'a Göre Dinamik Tool Kullanımı

### 5.1 Nasıl Çalışır?

Sistem **hardcoded iş akışları** kullanmaz. Hangi araçların çağrılacağı ve hangi sırada çağrılacağı tamamen Claude'un doğal dil anlama kapasitesine bırakılmıştır.

Claude'a sağlanan bilgiler:
1. **System Prompt**: Araçların ne işe yaradığı, çalışma prensipleri, örnek akış
2. **Tool Schemas**: Her aracın parametreleri ve açıklamaları (input_schema)
3. **Bugünün Tarihi**: Tarih hesaplamaları için referans noktası

Claude bu bilgileri kullanarak:
- Kullanıcının niyetini anlar ("rötar yapan uçuşlar" = `status="delayed"`)
- Türkçe terimleri teknik parametrelere çevirir ("şikayet" = complaints, "iade" = refund)
- Birden fazla veri kaynağı gerektiğinde zincirleme plan oluşturur
- Eksik veri olduğunda alternatif araç çağrısı yapar

### 5.2 Dinamik Karar Verme Örnekleri

**Örnek 1 - Tek araç yeterli:**
```
Soru: "TK-1045 uçuşunun durumu nedir?"
Karar: Tek bir uçuş sorgusu yeterli
Akış: get_flight_status(flight_number="TK-1045") -> Yanıt
```

**Örnek 2 - Zincirleme araç gerekli:**
```
Soru: "Son 1 ayda kötü hava nedeniyle rötar yapan uçuşlardan gelen şikayetler
       ve bu yolcuların bilet iade oranı"
Karar: 3 farklı veri kaynağı gerekli, sıralı çağrı
Akış:
  1. get_flight_status(delay_reason="weather", date_from="...", date_to="...")
  2. get_passenger_complaints(flight_numbers=[adım 1'den gelen numaralar])
  3. get_ticket_cancellations(flight_numbers=[adım 1'den gelen numaralar])
  4. Sentez: şikayet dağılımı + iade oranı hesaplaması
```

**Örnek 3 - Çapraz analiz aracı kullanımı:**
```
Soru: "Bakım kayıtlarının uçuş gecikmelerine etkisi"
Karar: Hazır çapraz analiz aracı mevcut
Akış: run_cross_analysis(analysis_type="maintenance_delay_correlation") -> Yanıt
```

### 5.3 Hata Durumlarında Adaptasyon

Bir araç hata döndürdüğünde veya sonuç boş geldiğinde, Claude:
- Hata mesajını değerlendirir
- Alternatif parametrelerle tekrar dener veya farklı bir araç kullanır
- Kullanıcıya mevcut verilerle yanıt verir ve eksik bilgiyi belirtir

---

## 6. Framework ve Teknoloji Tercihi

| Bileşen | Teknoloji | Tercih Gerekçesi |
|---------|-----------|------------------|
| **LLM** | Claude (Anthropic API) | Native tool use desteği, Türkçe dil kapasitesi, güçlü muhakeme yeteneği |
| **Agent Framework** | Sıfırdan (orchestrator.py) | Claude'un tool use API'si yeterli; LangChain/CrewAI gibi framework'lere gerek yok, daha az bağımlılık, daha fazla kontrol |
| **Backend API** | FastAPI | Async desteği, otomatik OpenAPI dokümantasyonu, Pydantic validasyon |
| **Frontend** | Streamlit | Hızlı prototipleme, yerleşik chat bileşenleri, Python-native |
| **Veritabanı** | SQLite | Sıfır konfigürasyon, tek dosya, yeterli performans (demo ölçeği) |
| **Dil** | Python 3.10+ | Anthropic SDK desteği, veri işleme ekosistemi |

### 6.1 Neden Kendi Orchestrator'ımız?

LangChain, CrewAI gibi framework'ler yerine minimal bir orchestrator tercih edildi:

- **Şeffaflık**: Agentic döngünün her adımı doğrudan kontrol edilebilir
- **Hata ayıklama**: Framework soyutlamaları olmadan hata kaynağı hızlıca tespit edilir
- **Bağımlılık minimizasyonu**: Sadece `anthropic` SDK'sı yeterli
- **Claude'un native tool use**: `stop_reason` + `tool_use` blokları zaten tam bir agent döngüsü sağlıyor

---

## 7. İşlem Akışı (Prompt Processing Steps)

```
1.  Kullanıcı Girdisi    -> Doğal dilde Türkçe soru (Streamlit veya API)
2.  API Katmanı          -> /query endpoint'ine POST request
3.  Orchestrator Başlatma -> System prompt + kullanıcı sorusu + tool tanımları
4.  Claude API İsteği    -> messages + tools ile Claude'a gönderim
5.  Claude Analizi       -> Soru analiz edilir, gerekli araçlar belirlenir
6.  Tool Çağrısı         -> Claude tool_use bloğu döndürür (araç adı + parametreler)
7.  Tool Yürütme         -> Python fonksiyonu SQLite'ı sorgular
8.  Sonuç İletimi        -> Tool sonucu JSON olarak messages'a eklenir
9.  Döngü Kontrolü       -> stop_reason kontrol edilir:
                             - tool_use ise -> Adım 4'e dön
                             - end_turn ise -> Adım 10'a geç
10. Sentez               -> Claude tüm verileri birleştirip Türkçe yanıt oluşturur
11. Çıktı                -> JSON response: yanıt + kullanılan araçlar + adımlar + süre
```

---

## 8. Verimlilik ve Güvenlik

### 8.1 Verimlilik

- **Sorgu limitleri**: Her araç en fazla 50 satır döndürür, büyük veri setlerinde bağlam penceresi korunur
- **Özet istatistikler**: Ham verinin yanında summary döndürülerek Claude'un hızlı analiz yapması sağlanır
- **Maksimum iterasyon**: 10 iterasyon limiti ile sonsuz döngü ve aşırı API maliyeti önlenir
- **Çapraz analiz aracı**: Sık kullanılan JOIN sorguları önceden tanımlanmış, her seferinde birden fazla araç çağrısı yapılması gerekmez
- **Dinamik tarih**: System prompt'ta bugünün tarihi dinamik olarak enjekte edilir, yanlış tarih aralığı sorguları önlenir

### 8.2 Güvenlik

- **SQL Injection koruması**: Tüm SQLite sorguları parametreli (`?` placeholder)
- **Hata izolasyonu**: Araç hataları try/except ile yakalanır, hata mesajı Claude'a iletilir, sistem çökmez
- **API key güvenliği**: `.env` dosyasında saklanır, `.gitignore` ile repo'ya dahil edilmez
- **Girdi validasyonu**: Tool şemalarındaki enum tanımları ile geçersiz parametre değerleri engellenir
- **Veri sınırlandırma**: Araçlar en fazla 50 satır döndürür, büyük veri sızıntısı önlenir
- **Türkçe karakter desteği**: `ensure_ascii=False` ile encoding sorunları önlenir

### 8.3 Ölçeklenebilirlik Notları

Mevcut mimari demo ölçeğinde tasarlanmıştır. Üretim ortamına taşınırken:
- SQLite yerine PostgreSQL kullanılabilir
- FastAPI'ye kimlik doğrulama (JWT/OAuth) eklenebilir
- Rate limiting ile API çağrı maliyetleri kontrol altına alınabilir
- Araç sonuçları Redis ile önbelleğe alınabilir
- Streamlit yerine kurumsal bir frontend framework'ü (React) tercih edilebilir

---

## 9. Veritabanı Şeması

```
flights (189 kayıt)
├── flight_number (PK)
├── origin, destination (IATA kodları)
├── departure_time, arrival_time
├── delay_minutes, delay_reason
├── aircraft_type, crew_issues, status
│
├──< passenger_complaints (170 kayıt)
│     ├── complaint_id (PK)
│     ├── flight_number (FK)
│     ├── customer_id, category, subcategory
│     ├── description (Türkçe), status, priority
│     └── created_at, resolved_at
│
├──< ticket_cancellations (139 kayıt)
│     ├── ticket_id (PK)
│     ├── flight_number (FK)
│     ├── customer_id, cancel_reason
│     ├── refund_status, refund_amount
│     └── cancel_date
│
└──< crew_assignments (1456 kayıt)
      ├── assignment_id (PK)
      ├── flight_number (FK)
      ├── crew_member_id, crew_name
      ├── role, status, replacement_id
      └──

weather_reports (240 kayıt)
├── id (PK)
├── airport_code, report_date
├── condition, visibility_km
├── wind_speed_knots, temperature_c
└── is_disruptive

maintenance_logs (47 kayıt)
├── log_id (PK)
├── aircraft_reg, aircraft_type
├── maintenance_type, description (Türkçe)
├── start_time, end_time
├── status, affected_flights
└──
```

---

## 10. API Endpoint'leri

| Method | Endpoint | Açıklama | Request | Response |
|--------|----------|----------|---------|----------|
| POST | `/query` | Doğal dilde soru gönder | `{"prompt": "..."}` | `{"answer", "tools_used", "execution_steps", "processing_time"}` |
| GET | `/health` | Sistem sağlık kontrolü | - | `{"status": "ok", "tools_available": 7}` |
| GET | `/tools` | Mevcut araç şemaları | - | Tool tanımları listesi |
