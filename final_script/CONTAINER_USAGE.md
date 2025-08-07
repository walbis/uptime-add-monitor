# Container Kullanım Kılavuzu

## 🐳 Container Mode

Script artık container olarak çalışabilir ve environment variable'ları kullanarak girdi alabilir.

### Gereksinimler
- Docker
- Docker Compose
- Excel dosyası (`oc-cluster.xlsx`)

### Çalıştırma Yöntemleri

#### 1. Docker Compose ile (Önerilen)
```bash
# Tüm servisleri başlat
docker-compose up -d

# Sadece script'i çalıştır (manual profile)
docker-compose --profile manual up oc-cluster-monitor
```

#### 2. Docker Run ile
```bash
# Docker image'ını build et
docker-compose build oc-cluster-monitor

# Script'i manuel çalıştır
docker run --rm \
  -v $(pwd)/documents:/app/data:ro \
  -e EXCEL_FILE=/app/data/oc-cluster.xlsx \
  -e UPTIME_KUMA_URL=http://host.docker.internal:3000 \
  -e UPTIME_KUMA_USERNAME=admin \
  -e UPTIME_KUMA_PASSWORD=admin123 \
  -e DRY_RUN=false \
  -e VERBOSE=true \
  --network=host \
  uptime-kuma-oc-cluster-monitor:latest
```

### Environment Variables

| Variable | Açıklama | Örnek Değer | Zorunlu |
|----------|----------|-------------|---------|
| `EXCEL_FILE` | Excel dosyasının container içindeki path'i | `/app/data/oc-cluster.xlsx` | ✅ |
| `UPTIME_KUMA_URL` | Uptime Kuma sunucu URL'i | `http://uptime-kuma:3001` | ✅ |
| `UPTIME_KUMA_USERNAME` | Uptime Kuma kullanıcı adı | `admin` | ✅ |
| `UPTIME_KUMA_PASSWORD` | Uptime Kuma şifresi | `admin123` | ✅ |
| `DRY_RUN` | Test modu (`true`/`false`) | `false` | ❌ |
| `VERBOSE` | Detaylı log (`true`/`false`) | `true` | ❌ |

### Volume Mounting

Excel dosyalarınızı container'a mount etmeniz gerekir:

```bash
# Local documents klasörünü container'a mount et
-v ./documents:/app/data:ro

# Başka bir klasör
-v /path/to/excel/files:/app/data:ro
```

### Network Ayarları

#### Docker Compose ile
- Container'lar aynı network'te olduğu için `http://uptime-kuma:3001` kullanın

#### Docker Run ile
- `--network=host` kullanın ya da
- `http://host.docker.internal:3000` kullanın

### Örnek Docker Compose Konfigürasyonu

```yaml
version: '3.8'

services:
  uptime-kuma:
    image: louislam/uptime-kuma:1
    container_name: uptime-kuma
    restart: unless-stopped
    ports:
      - "3000:3001"
    volumes:
      - uptime-kuma-data:/app/data

  oc-cluster-monitor:
    build:
      context: ./final_script
      dockerfile: Dockerfile
    container_name: oc-cluster-monitor
    depends_on:
      - uptime-kuma
    volumes:
      - ./documents:/app/data:ro
    environment:
      - EXCEL_FILE=/app/data/oc-cluster.xlsx
      - UPTIME_KUMA_URL=http://uptime-kuma:3001
      - UPTIME_KUMA_USERNAME=admin
      - UPTIME_KUMA_PASSWORD=admin123
      - DRY_RUN=false
      - VERBOSE=true
    restart: "no"
    profiles:
      - manual  # Sadece istendiğinde çalıştır

volumes:
  uptime-kuma-data:
```

### Çalıştırma Örnekleri

#### Test Modu (Dry Run)
```bash
# Environment variable ile
docker-compose run --rm \
  -e DRY_RUN=true \
  oc-cluster-monitor

# Profile ile
docker-compose --profile manual up oc-cluster-monitor
```

#### Production Modu
```bash
# Monitörleri gerçekten oluştur
docker-compose run --rm \
  -e DRY_RUN=false \
  -e VERBOSE=true \
  oc-cluster-monitor
```

#### Farklı Excel Dosyası
```bash
# Farklı excel dosyası kullan
docker run --rm \
  -v /path/to/other/excel:/app/data:ro \
  -e EXCEL_FILE=/app/data/other-clusters.xlsx \
  -e UPTIME_KUMA_URL=http://host.docker.internal:3000 \
  -e UPTIME_KUMA_USERNAME=admin \
  -e UPTIME_KUMA_PASSWORD=admin123 \
  uptime-kuma-oc-cluster-monitor:latest
```

### Troubleshooting

#### Bağlantı Hatası
```
ERROR - Failed to connect or login: unable to connect
```
**Çözüm**: 
- Network ayarlarını kontrol edin
- Uptime Kuma'nın çalıştığından emin olun
- URL'i doğrulayın (`http://uptime-kuma:3001` docker-compose ile)

#### Excel Dosyası Bulunamadı
```
Error: Excel file not found: /app/data/oc-cluster.xlsx
```
**Çözüm**:
- Volume mount'un doğru olduğunu kontrol edin
- Excel dosyasının mount edilen klasörde olduğunu kontrol edin

#### Kimlik Doğrulama Hatası
```
ERROR - Failed to connect or login: Incorrect username or password
```
**Çözüm**:
- Username/password environment variable'larını kontrol edin
- Uptime Kuma'da admin kullanıcısının oluşturulduğunu kontrol edin

### İnteraktif Mode vs Container Mode

Script otomatik olarak çalışma modunu tespit eder:

- **Environment variables varsa**: Container mode
- **Environment variables yoksa**: Interactive mode (kullanıcıdan input ister)

Bu sayede aynı script hem interactive hem container olarak çalışabilir!