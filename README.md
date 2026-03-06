# Week 5 Homework — Multi-Container Data Processor

Kubernetes üzerinde çalışan, Apache web loglarını indiren, işleyen ve izleyen çok konteynerli bir pod uygulaması.

---

## Mimari

```
┌─────────────────────────────────────────────────────┐
│                 data-processor-pod                  │
│                                                     │
│  [init] data-initializer                            │
│    └── Apache loglarını indirir → /data             │
│                                                     │
│  [main] data-processor                              │
│    └── Logları parse eder → CSV + PostgreSQL + Redis│
│                                                     │
│  [sidecar] file-monitor                             │
│    └── /data dizinindeki değişiklikleri izler       │
│                                                     │
│  [sidecar] metrics-collector                        │
│    └── CPU / RAM / Disk metriklerini loglar         │
│                                                     │
│  Shared Volume: /data (PVC 2Gi)                     │
└─────────────────────────────────────────────────────┘
         │                        │
    postgres-pod              redis-pod
    (apache_logs tablosu)     (ip_count, recent_ips)
```

---

## Dosya Yapısı

```
hw_week_05/
├── src/
│   ├── data_downloader.py      # Init container — log dosyasını indirir
│   ├── log_processor.py        # Ana container — logları işler
│   ├── file_monitor.py         # Sidecar 1 — dosya değişikliklerini izler
│   └── metrics_collector.py    # Sidecar 2 — sistem metriklerini toplar
├── Dockerfile                  # Multi-stage build
├── requirements.txt
├── data-processor-pod.yaml     # 4 konteynerli ana pod
├── postgres-pod.yaml           # PostgreSQL pod + service
├── redis-pod.yaml              # Redis pod + service
├── storage-pvc.yaml            # PersistentVolumeClaim (2Gi)
├── app-config.yaml             # ConfigMap
├── db-secret.yaml              # Secret (git'e gitmez!)
└── .gitignore
```

---

## Kurulum

### Gereksinimler
- Docker Desktop
- Kubernetes (Docker Desktop üzerinden aktif edilmiş)
- kubectl

### 1. Docker Image'larını Build Et

```bash
docker build --target data-initializer -t data-initializer:latest . && \
docker build --target data-processor -t data-processor:latest . && \
docker build --target file-monitor -t file-monitor:latest . && \
docker build --target metrics-collector -t metrics-collector:latest .
```

### 2. Kubernetes Kaynaklarını Deploy Et

```bash
# Önce config ve secret
kubectl apply -f app-config.yaml
kubectl apply -f db-secret.yaml
kubectl apply -f storage-pvc.yaml

# Servisler ve podlar
kubectl apply -f postgres-pod.yaml
kubectl apply -f redis-pod.yaml
kubectl apply -f data-processor-pod.yaml
```

### 3. Durumu Kontrol Et

```bash
kubectl get all
```

Beklenen çıktı:
```
NAME                     READY   STATUS    RESTARTS   AGE
pod/data-processor-pod   3/3     Running   0          ...
pod/postgres-pod         1/1     Running   0          ...
pod/redis-pod            1/1     Running   0          ...
```

---

## Doğrulama

### PostgreSQL — Kayıtları Kontrol Et
```bash
kubectl exec -it postgres-pod -- sh -c \
  'psql -U $POSTGRES_USER -d $POSTGRES_DB -c "SELECT COUNT(*) FROM apache_logs;"'
```

### Redis — IP İstatistikleri
```bash
# Son IP listesi (son 100)
kubectl exec -it redis-pod -- redis-cli LLEN recent_ips

# IP sayımları
kubectl exec -it redis-pod -- redis-cli KEYS "ip_count:*"
```

### Logları İzle
```bash
kubectl logs data-processor-pod -c data-processor
kubectl logs data-processor-pod -c file-monitor
kubectl logs data-processor-pod -c metrics-collector
```

---

## Konfigürasyon

### app-config.yaml (ConfigMap)
| Key | Açıklama | Varsayılan |
|-----|----------|------------|
| `processing_interval` | Log işleme aralığı (saniye) | `60` |
| `log_level` | Log seviyesi | `INFO` |
| `metrics_interval` | Metrik toplama aralığı (saniye) | `30` |
| `postgres_db` | Veritabanı adı | `logsdb` |

### db-secret.yaml (Secret)
| Key | Açıklama |
|-----|----------|
| `postgres_user` | PostgreSQL kullanıcı adı |
| `postgres_password` | PostgreSQL şifresi |

> ⚠️ `db-secret.yaml` dosyası `.gitignore`'a eklenmiştir, GitHub'a gönderilmez.

---

## Veri Kaynağı

[Elastic Examples — Apache Logs](https://github.com/elastic/examples/tree/master/Common%20Data%20Formats/apache_logs)