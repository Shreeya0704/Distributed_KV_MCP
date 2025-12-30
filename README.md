# AI-Orchestrated Distributed Key-Value Store

A high-availability, consistent, and fault-tolerant distributed storage system featuring an AI-native management layer via the **Model Context Protocol (MCP)**.

## 🚀 Key Architectural Features
* **Topology:** 5-node distributed cluster containerized with Docker.
* **Consistency:** Quorum-based write protocol (N=3, W=2) to ensure data integrity.
* **Orchestration:** Integrated MCP server allowing LLMs (Claude/Gemini) to inspect health and manage state.
* **Resilience:** Designed to survive a loss of up to 1 concurrent node failure while maintaining quorum.

## 🛠 Tech Stack
* **Language:** Python 3.11+
* **Frameworks:** FastMCP, FastAPI
* **Infrastructure:** Docker, Docker-Compose
* **Protocol:** Model Context Protocol (MCP)

## 🚦 Quick Start

### 1. Spin up the cluster:
```bash
# Navigate to the 'distributed_kv_store' directory first
docker-compose up -d
```

### 2. Seed the cluster with data (Optional):
```bash
python scripts/seed_data.py
```

### 3. Launch the AI Manager:
```bash
# Replace with the absolute path to your Python executable if needed
npx @modelcontextprotocol/inspector python mcp_server.py
```
Open the URL provided by the Inspector (e.g., `http://localhost:6274`) to begin managing the cluster with AI.
