# Havacılık Operasyonları Dinamik Raporlama Sistemi

Turkish Technology Akıllı Otomasyon Müdürlüğü için geliştirilmiş **Agentic AI** sistemi. Havacılık operasyonları hakkında doğal dilde Türkçe sorular sorun, sistem otomatik olarak gerekli veri kaynaklarını belirlesin, sorgulasın ve analiz sonuçlarını sunsun.

## Sistem Nasıl Çalışır?

1. Kullanıcı Türkçe doğal dilde bir soru yazar
2. Claude, soruyu analiz ederek hangi araçların gerekli olduğuna karar verir
3. Araçlar sırasıyla çağrılır, ara sonuçlar değerlendirilir
4. Tüm veriler sentezlenerek Türkçe yanıt üretilir

**Hardcoded iş akışı yoktur** - hangi araçların hangi sırada çağrılacağı tamamen Claude'un dinamik kararına bağlıdır.

## Özellikler

- **7 farklı veri aracı**: Uçuş durumu, yolcu şikayetleri, bilet iptalleri, hava durumu, bakım kayıtları, ekip atamaları, çapraz analiz
- **Agentic AI döngüsü**: Claude, soruya göre hangi araçları kullanacağına dinamik olarak karar verir
- **Çoklu araç zincirleme**: Karmaşık sorular için birden fazla araç sırayla çağrılır
- **Türkçe doğal dil**: Tüm soru-cevaplar Türkçe
- **Şeffaf izleme**: Hangi araçların hangi sırayla çağrıldığı görüntülenir
- **Çapraz analiz**: Birden fazla tabloyu birleştiren hazır analiz sorguları

## Kurulum

```bash
# Sanal ortam oluştur
python3 -m venv venv
source venv/bin/activate

# Bağımlılıkları yükle
pip install -r requirements.txt

# Veritabanını oluştur ve örnek verilerle doldur
python -m database.seed_data

# API anahtarını ayarla (.env dosyasına ekle)
echo 'ANTHROPIC_API_KEY="sk-ant-..."' > .env
```

## Çalıştırma

### Streamlit UI (Önerilen)
```bash
source venv/bin/activate
streamlit run ui/app.py --server.headless true
```
Tarayıcıda `http://localhost:8501` adresini açın.

### FastAPI API
```bash
source venv/bin/activate
uvicorn api.main:app --reload
```

API'ye istek göndermek için:
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Son 1 ayda en çok rötar yapan uçuşlar hangileri?"}'
```

## Örnek Sorular

**Temel Sorgular:**
- "Son 1 ayda en çok rötar yapan 5 uçuş hangisi?"
- "IST-ESB hattında gecikme nedenleri nelerdir?"
- "Açık şikayet sayısı kaç? Hangi kategorilerde yoğunlaşıyor?"
- "Bekleyen iade talepleri ve toplam tutar ne kadar?"

**Çapraz Analiz Sorguları (Case Study Örnekleri):**
- "Son 1 ayda kötü hava koşulları nedeniyle rötar yapan uçuşlardan gelen yolcu şikayetlerini ve bu yolcuların bilet iade oranını analiz et"
- "En çok yolcu şikayetine sebep veren kategorideki uçuşların gecikme toplam süresi nedir?"

**Operasyonel Sorgular:**
- "Teknik bakım nedeniyle geciken uçuşlar hangileri?"
- "Ekip sorunları yaşanan uçuşlar ve etkileri nelerdir?"
- "Kötü hava koşullarının uçuşlara etkisi ne oldu?"

## Proje Yapısı

```
├── README.md                    # Bu dosya
├── requirements.txt             # Python bağımlılıkları
├── architecture.md              # Detaylı mimari dokümantasyon
├── architecture.mermaid         # Mimari diyagram (Mermaid)
├── tool_schemas.json            # Araç şemaları (JSON)
├── tool_schemas.yaml            # Araç şemaları (YAML)
├── .env                         # API anahtarı (repo'ya dahil değil)
├── database/
│   ├── models.py                # SQLite tablo tanımları
│   └── seed_data.py             # Gerçekçi mock veri üretimi
├── tools/
│   ├── flight_status.py         # Uçuş durumu aracı
│   ├── passenger_complaints.py  # Yolcu şikayetleri aracı
│   ├── ticket_cancellation.py   # Bilet iptal/iade aracı
│   ├── weather_api.py           # Hava durumu aracı
│   ├── maintenance_logs.py      # Bakım kayıtları aracı
│   ├── crew_assignments.py      # Ekip atamaları aracı
│   └── cross_analysis.py        # Çapraz analiz aracı
├── agent/
│   ├── orchestrator.py          # Agentic döngü (ana mantık)
│   ├── tool_registry.py         # Claude API tool tanımları
│   └── prompts.py               # Türkçe sistem prompt'u
├── api/
│   └── main.py                  # FastAPI uygulaması
└── ui/
    └── app.py                   # Streamlit chat arayüzü
```

## Dokümantasyon

- **[architecture.md](architecture.md)**: Detaylı mimari açıklama - genel bakış, tool tanımları ve sıralama, ara veri/state yönetimi, dinamik tool kullanımı, framework tercihi, verimlilik ve güvenlik
- **[architecture.mermaid](architecture.mermaid)**: Mimari diyagram
- **[tool_schemas.json](tool_schemas.json)**: Araç şemaları (JSON formatı)
- **[tool_schemas.yaml](tool_schemas.yaml)**: Araç şemaları (YAML formatı)

## Teknoloji Yığını

| Bileşen | Teknoloji | Gerekçe |
|---------|-----------|---------|
| LLM | Claude (Anthropic API) | Native tool use, Türkçe desteği |
| Agent | Özel orchestrator | Framework bağımlılığı yok, tam kontrol |
| Backend | FastAPI | Async, otomatik dokümantasyon |
| Frontend | Streamlit | Hızlı prototipleme, chat bileşenleri |
| Veritabanı | SQLite | Sıfır konfigürasyon, taşınabilir |
