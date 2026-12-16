{{- define "jobbot.appEnv" -}}
- name: POSTGRES_PASSWORD
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: POSTGRES_PASSWORD}}
- name: DATABASE_URL                          # $(VAR) expands the env var defined above
  value: "postgresql+asyncpg://jobbot:$(POSTGRES_PASSWORD)@db:5432/jobbot"
- name: JWT_SECRET_KEY
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: JWT_SECRET_KEY}}
- name: APP_URL
  value: {{ .Values.app.appUrl | default (printf "https://%s" .Values.host) | quote }}
- name: SMTP_HOST
  value: {{ .Values.app.smtpHost | quote }}
- name: SMTP_PORT
  value: {{ .Values.app.smtpPort | quote }}
- name: SMTP_USER
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: SMTP_USER, optional: true}}
- name: SMTP_PASSWORD
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: SMTP_PASSWORD, optional: true}}
- name: EMAIL_FROM
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: EMAIL_FROM, optional: true}}
- name: EMAIL_REPLY_TO
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: EMAIL_REPLY_TO, optional: true}}
- name: NOTIFY_URL
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: NOTIFY_URL, optional: true}}
- name: GITHUB_TOKEN
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: GITHUB_TOKEN, optional: true}}
- name: OLLAMA_URL
  value: {{ .Values.ollama.url | quote }}
- name: OLLAMA_MODEL
  value: {{ .Values.ollama.model | quote }}
- name: COOKIE_SECURE
  value: {{ .Values.app.cookieSecure | quote }}
- name: TRUST_CF_CONNECTING_IP
  value: {{ .Values.app.trustCfConnectingIp | quote }}
- name: DOCS_ENABLED
  value: {{ .Values.app.docsEnabled | quote }}
{{- if .Values.contacts.enabled }}
- name: CONTACTS_URL
  value: "http://contacts:8100"
- name: CONTACTS_TOKEN
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: CONTACTS_TOKEN}}
{{- end }}
{{- end }}

{{- define "jobbot.provisionEnv" -}}
- name: CONTACTS_DB_PASSWORD
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: CONTACTS_DB_PASSWORD, optional: true}}
- name: FEED_DB_PASSWORD
  valueFrom: {secretKeyRef: {name: {{ .Values.existingSecret }}, key: FEED_DB_PASSWORD, optional: true}}
{{- end }}

{{- define "jobbot.serviceDb" -}}
- name: DB_PASSWORD
  valueFrom: {secretKeyRef: {name: {{ .root.Values.existingSecret }}, key: {{ .key }}}}
- name: DATABASE_URL
  value: "postgresql+asyncpg://{{ .role }}:$(DB_PASSWORD)@db:5432/{{ .db }}"
{{- end }}

{{- define "jobbot.hardened" -}}
allowPrivilegeEscalation: false
readOnlyRootFilesystem: true
runAsNonRoot: true
capabilities: {drop: ["ALL"]}
{{- end }}

{{- define "jobbot.apiImage" -}}
"{{ .Values.image.api }}:{{ .Values.image.tag }}"
{{- end }}
