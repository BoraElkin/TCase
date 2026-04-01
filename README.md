# Agentic AI - Havacılık Operasyonları

Turkish Technology Akıllı Otomasyon Müdürlüğü için geliştirilmiş Agentic AI sistemi. Havacılık operasyonları hakkında doğal dilde Türkçe sorular sorun, sistem otomatik olarak gerekli veri kaynaklarını sorgulayıp analiz sonuçlarını sunar.

## Özellikler

- **7 farklı veri aracı**: Uçuş durumu, yolcu şikayetleri, bilet iptalleri, hava durumu, bakım kayıtları, ekip atamaları, çapraz analiz
- **Agentic AI döngüsü**: Claude, soruya göre hangi araçları kullanacağına dinamik olarak karar verir
- **Çoklu araç zincirleme**: Karmaşık sorular için birden fazla araç sırayla çağrılır
- **Türkçe doğal dil**: Tüm soru-cevaplar Türkçe
- **Şeffaf izleme**: Hangi araçların hangi sırayla çağrıldığı görüntülenir

## Kurulum

```bash
# Bağımlılıkları yükle
pip install -r requirements.txt

# Veritabanını oluştur ve örnek verilerle doldur
python -m database.seed_data

# ANTHROPIC_API_KEY ortam değişkenini ayarla
export ANTHROPIC_API_KEY="sk-ant-..."
```

## Çalıştırma

### Streamlit UI (Önerilen)
```bash
streamlit run ui/app.py
```

### FastAPI API
```bash
uvicorn api.main:app --reload
```

API'ye istek göndermek için:
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Son 1 ayda en çok rötar yapan uçuşlar hangileri?"}'
```

## Örnek Sorular

- "Son 1 ayda en çok rötar yapan 5 uçuş hangisi?"
- "IST-ESB hattında gecikme nedenleri nelerdir?"
- "Kötü hava koşullarının uçuşlara etkisi ne oldu?"
- "Açık şikayet sayısı kaç? Hangi kategorilerde yoğunlaşıyor?"
- "Teknik bakım nedeniyle geciken uçuşlar hangileri?"
- "Son 1 ayda iptal edilen uçuşlardan gelen şikayetler neler?"
- "Ekip sorunları yaşanan uçuşlar ve etkileri nelerdir?"
- "Bekleyen iade talepleri ve toplam tutar ne kadar?"

## Proje Yapısı

```
├── README.md                    # Bu dosya
├── requirements.txt             # Python bağımlılıkları
├── architecture.md              # Mimari dokümantasyon
├── architecture.mermaid         # Mimari diyagram
├── tool_schemas.json            # Araç şemaları (JSON)
├── database/
│   ├── models.py                # SQLite tablo tanımları
│   └── seed_data.py             # Örnek veri üretici
├── tools/
│   ├── flight_status.py         # Uçuş durumu aracı
│   ├── passenger_complaints.py  # Yolcu şikayetleri aracı
│   ├── ticket_cancellation.py   # Bilet iptal aracı
│   ├── weather_api.py           # Hava durumu aracı
│   ├── maintenance_logs.py      # Bakım kayıtları aracı
│   ├── crew_assignments.py      # Ekip atamaları aracı
│   └── cross_analysis.py        # Çapraz analiz aracı
├── agent/
│   ├── orchestrator.py          # Agent döngüsü
│   ├── tool_registry.py         # Araç tanımları
│   └── prompts.py               # Sistem prompt'u
├── api/
│   └── main.py                  # FastAPI uygulaması
└── ui/
    └── app.py                   # Streamlit arayüzü
```

## Mimari

Detaylı mimari bilgi için [architecture.md](architecture.md) dosyasına bakın.
