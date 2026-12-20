# Безопасность контура проекта 

## 1. Политика доступа сервиса (принцип наименьших привилегий)

Сервис работает под отдельной ролью задачи (`quantflow-var07-app`). Доступ открыт только к своему бакету `cloud-lab-var07`, таблице итогов и рабочей очереди, и только по защищённому соединению (`aws:SecureTransport = true`):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadRawQuotes",
      "Effect": "Allow",
      "Action": ["s3:GetObject"],
      "Resource": ["arn:aws:s3:::cloud-lab-var07/raw/*"],
      "Condition": { "Bool": { "aws:SecureTransport": "true" } }
    },
    {
      "Sid": "WriteEncryptedReports",
      "Effect": "Allow",
      "Action": ["s3:PutObject"],
      "Resource": ["arn:aws:s3:::cloud-lab-var07/reports/*"],
      "Condition": { "Bool": { "aws:SecureTransport": "true" } }
    },
    {
      "Sid": "KmsEnvelopeAccess",
      "Effect": "Allow",
      "Action": ["kms:GenerateDataKey", "kms:Decrypt"],
      "Resource": ["arn:aws:kms:sa-east-1:123456789012:key/*"]
    },
    {
      "Sid": "DynamoDbRiskResults",
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"],
      "Resource": ["arn:aws:dynamodb:sa-east-1:123456789012:table/quantflow-var07-risk-results"]
    },
    {
      "Sid": "DenyInsecureTransport",
      "Effect": "Deny",
      "Action": "s3:*",
      "Resource": "*",
      "Condition": { "Bool": { "aws:SecureTransport": "false" } }
    }
  ]
}
```

## 2. Модель угроз (связь с рубежами схемы)

| Актив | Угроза | Рубеж на схеме | Мера защиты | Как проверено |
| :--- | :--- | :--- | :--- | :--- |
| Трафик `/v1/*` и котировки `GOLF` | Перехват и подмена трафика в сети (MITM) | Рубеж 1 (внешний контур / API Gateway + TLS) | TLS 1.3 (`TLS_AES_256_GCM_SHA384`), сертификат `CN=indicators-var07` (P-384), проверка SAN и цепочки УЦ | `openssl s_client` подтвердил TLS 1.3; `curl` без `ca.crt` и с чужим именем отклонён (`exit 60`) |
| Изменяющие запросы `POST /v1/indicators` | Вызов интерфейса посторонним участником | Рубеж 2 (шлюз / pre-routing JWT) | Проверка токена Bearer (`HS256`, `exp=420с`), секрет вне образа (Secrets Manager / `.env`) | Запрос без токена и с подменённым payload отклонён с кодом `401` |
| Вычислительные ресурсы сервиса | Исчерпание ресурсов (DoS / перебор) | Рубеж 1–2 (ограничитель частоты) | Алгоритм «ведро токенов» (`RPS=5`, `BURST=6`) на адрес клиента | Отправка 12 запросов подряд вернула `429` и счётчик в `/metrics` |
| Отчёты в S3 (`cloud-lab-var07`) | Утечка отчётов при доступе к носителю или копированию | Рубеж 3 (хранилище + AWS KMS) | Конвертное шифрование `AES-256-GCM` + `AAD=GOLF`, главный ключ не покидает KMS | Разбор конверта из S3; при подмене AAD или отключении ключа расшифрование падает |
| Модель риска (`risk-model`) | Внедрение инструкций во входные данные / отравление | Рубеж 2–3 (валидация входа + изоляция роли) | Строгая типизация JSON (`PredictRequest`), отдельный сервис без прав записи в хранилище отчётов | Невалидный JSON / отрицательные цены отклоняются с `400`/`422`; роль `risk-model` не имеет прав записи в S3 |
| Секрет подписи токенов (`JWT_SECRET`) | Утечка ключа из Docker-образа или git | Сборка и хранение секретов (Secrets Manager) | Передача только через переменные среды при запуске; `.key`/`.crt`/`.env` в `.dockerignore` и `.gitignore` | Проверено отсутствие ключей и секретов в слоях образа и `compose.yaml` |