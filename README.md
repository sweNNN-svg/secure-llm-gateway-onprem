# Secure Enterprise GenAI Gateway (Dockerized & KVKK Compliant)

On-Prem çalışan, internete ihtiyaç duymayan, ChatGPT benzeri arayüz + DLP kontrollü GenAI gateway.

## Features

- ✅ %100 On-Premise (İnternet gerektirmez)
- ✅ Built-in DLP (Hassas Veri Sızıntısı Koruması)
- ✅ Docker-Based Deployment (Tek komutla kurulum)
- ✅ Resource Monitoring (cAdvisor entegreli)

## Architecture

- **Ollama**: Model motoru (OpenAI uyumlu API `/v1/...`)
- **Open WebUI**: ChatGPT benzeri arayüz
- **Gateway (FastAPI)**: DLP + Proxy (TCKN / kredi kartı bloklama)
- **cAdvisor**: Container CPU/RAM gözlemi

## Quick Start

```bash
chmod +x setup.sh
./setup.sh llama3
