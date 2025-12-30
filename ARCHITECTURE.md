# System Architecture Overview

This document outlines the architecture of the AI-Managed Distributed Key-Value Store. The system is designed for high availability and fault tolerance, inspired by principles from Amazon's DynamoDB.

```
+--------------------------+      +---------------------------+
|    AI Agent / User       |      |    MCP Inspector (UI)     |
+--------------------------+      +---------------------------+
             |                                |
             | (stdin/stdout)                 | (Web Interface)
             v                                v
+-------------------------------------------------------------+
|          AI Control Plane (mcp_server.py)                     |
|                                                             |
| Tools:                                                      |
|  - inspect_cluster()                                        |
|  - data_read(key)                                           |
|  - data_write(key, value)                                   |
+-------------------------------------------------------------+
             |
             | (HTTP REST API)
             v
+--------------------------+      +---------------------------+
|   Coordinator Node       |----->|   Replica Node(s)         |
| (e.g., node-1 @ 8001)    |      | (e.g., node-2, node-3...) |
|                          |      |                           |
| - Consistent Hash Ring   |      | - `shelf` for persistence |
| - Quorum Logic (N,W,R)   |      | - Vector Clock on data    |
| - Vector Clock Merging   |      |                           |
+--------------------------+      +---------------------------+
             ^                                ^
             | (Gossip Protocol)              |
             v                                v
+-------------------------------------------------------------+
|        Cluster Membership & Failure Detection (Gossip)      |
+-------------------------------------------------------------+

```

### 1. Core Components

*   **Node:** A single FastAPI server instance that exposes a REST API for storing (`/storage`) and retrieving data. Each node uses Python's `shelf` module for local, persistent key-value storage.
*   **Coordinator:** Any node can act as a coordinator for a client request. The coordinator is responsible for routing the request to the correct nodes, enforcing quorum consistency, and handling data versioning.
*   **AI Control Plane (`mcp_server.py`):** An MCP (Model Context Protocol) server that acts as a bridge between an AI agent (or the MCP Inspector) and the cluster. It exposes the system's functionality as a set of "tools" that the AI can use to manage the cluster.

### 2. Data Distribution & Replication

*   **Consistent Hashing:** Data is distributed across the cluster using a consistent hash ring. Each key is hashed to a position on the ring, and the first node found clockwise from that position is the primary owner. This minimizes data movement when nodes join or leave.
    *   **Virtual Nodes:** To ensure even load distribution, each physical node is represented by 128 virtual nodes on the ring.
*   **Quorum-based Replication:** To ensure high availability and data durability, each key is replicated on **N** nodes (the "preference list"). The system uses a "sloppy quorum" approach for reads and writes:
    *   **N=3:** Each key is stored on 3 nodes.
    *   **W=2:** A write is considered successful if at least 2 of the 3 replicas confirm it.
    *   **R=2:** A read must receive responses from at least 2 of the 3 replicas.

### 3. Concurrency & Consistency

*   **Vector Clocks:** Every value stored in the database is tagged with a vector clock (`{node_id: version}`). This clock tracks the causal history of the data. When a read returns multiple versions from different replicas, the coordinator uses their vector clocks to:
    1.  Discard causally older (ancestor) versions.
    2.  Return all concurrent versions to the client for reconciliation if a conflict is detected.
*   **Eventual Consistency:** The system guarantees eventual consistency. If a client receives multiple concurrent versions, it is expected to merge them and write the resolved version back.

### 4. Fault Tolerance & Membership

*   **Gossip Protocol:** Nodes share their health status and membership information with each other periodically using a gossip protocol. This allows the cluster to decentrally detect when a node has failed without needing a central master.
*   **Hinted Handoff:** If a write is sent to a node that is temporarily down, a healthy node in the preference list will store a "hint" on behalf of the failed node. Once the failed node recovers, the hint is delivered, ensuring writes are not lost during temporary outages.
*   **Read Repair:** When a read operation detects that one replica has a stale (older) version of data, the coordinator sends a background request to update that node with the latest version, ensuring the cluster self-heals over time.
