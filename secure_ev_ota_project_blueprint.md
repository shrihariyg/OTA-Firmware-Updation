# Secure OTA Firmware Update System for Connected Electric Vehicles
## Comprehensive Research Blueprint, Architectural Design, and Implementation Plan

---

### Executive Summary
This document establishes the definitive, research-backed engineering blueprint for the academic project **“Secure OTA Firmware Update System for Connected Electric Vehicles”**. Grounded in primary literature, international automotive cybersecurity standards (ISO 24089, ISO/SAE 21434, UNECE R155/R156), and embedded systems best practices (AUTOSAR UCM, Uptane, IETF SUIT RFC 9019/9124, MCUboot, STM32 SBSFU), this proposal defines an end-to-end, testable prototype. The system uses a **FastAPI/MQTT Cloud Backend**, a **Raspberry Pi 3B Vehicle Gateway (SocketCAN)**, and an **STM32 ARM Cortex-M Target ECU** interconnected via **CAN 2.0B / CAN-FD**. The ECU implements dual-bank (A/B) flash execution, cryptographic authentication (ECDSA/Ed25519 + SHA-256), anti-rollback security counters, and a self-test health monitor with automated fail-safe rollback.

---

# 1. DOCUMENT INVENTORY AND RELEVANCE ANALYSIS

| ID | Document / Paper Title | Year | Publication / Source | Domain / Topics | Technology Stack | Relevance | Priority |
|---|---|---|---|---|---|---|---|
| **P1** | *AERO: Adaptive and Efficient Runtime-Aware OTA Updates for Energy-Harvesting IoT* (Wei et al.) | 2026 | arXiv:2601.16935 [cs.AR] | Embedded OTA, DAG Task Scheduling, State Consistency | TI MSP430FR5994, FRAM, EnergyTrace, DAG Scheduling | Runtime execution consistency, dependency blocks, atomic state recovery | **MEDIUM** |
| **P2** | *DBCSec: DBC File-Guided Secure Communication Mechanism for CAN-FD Bus* (Shen et al.) | 2025 | IEEE Trans. Dependable & Secure Computing (TDSC), Vol. 22, No. 6 | In-Vehicle Network Security, CAN-FD, Group Key Agreement | RPi 3B (BCM2837), STM32H743IIT6 (Cortex-M7), MCP2518FD, TinyJAMBU-128, HMAC-SHA256, Chebyshev polynomials, Shamir Secret Sharing | Hardware architecture (RPi 3B + STM32 + CAN), cryptographic execution benchmarks on Cortex-M | **HIGH** |
| **P3** | *Detecting Masquerade Attacks in Controller Area Networks Using Graph Machine Learning* (Marfo et al.) | 2025 | arXiv:2408.05427 [cs.CR] | CAN Bus Intrusion Detection, Masquerade Attacks, DBC Decoding | Python, NetworkX, node2vec, Random Forest, ROAD Dataset, DBC parsing | In-vehicle threat model, masquerade attack dynamics, CAN payload integrity verification | **MEDIUM** |
| **P4** | *Fostering Trust in Smart Inverters: A Framework for Firmware Update Management and Tracking in VPP Context* (Dayaratne et al.) | 2024 | arXiv:2404.18453 [cs.CR] | Firmware Update History, Verifiable Credentials, Trust Cycles | W3C DID / VC, ECDSA, SHA-256, Smart Contracts, REST API | Update manifests, firmware history tracking, dynamic trust state machine (Trustable/Semi-Trust/Distrust) | **HIGH** |
| **P5** | *OTA-Key: Over the Air Key Management for Flexible and Reliable IoT Device Provision* (Qian Zhang et al.) | 2024 | arXiv:2412.11564 [cs.CR] | Remote Key Management, Flash Memory Partitioning, Atomic Updates | STM32F429I-DISC1, C/C++, Python, AES-CBC, HMAC, ProVerif | Dual flash bank partitioning, atomic update protocol, power-loss resilience, formal verification | **HIGH** |
| **S1** | *ISO 24089:2023 - Road vehicles — Software update engineering* | 2023 | International Organization for Standardization | Automotive Software Update Engineering | Vehicle configuration, update campaigns, target ECU validation, fail-safe recovery | Software update package structure, verification lifecycle, rollback criteria | **HIGH** |
| **S2** | *ISO/SAE 21434:2021 - Road vehicles — Cybersecurity engineering* | 2021 | ISO / SAE International | Automotive Cybersecurity Engineering | TARA (Threat Analysis & Risk Assessment), cybersecurity lifecycle | Threat modeling (STRIDE / HEAVENS), security requirements, verification methods | **HIGH** |
| **S3** | *UNECE Regulation No. 156 (SUMS)* | 2021 | United Nations Economic Commission for Europe | Vehicle Type Approval, Software Update Management System | Software identification (RXSWIN), update integrity, traceability, compatibility | Vehicle-level update authorization, campaign tracking, audit trails | **HIGH** |
| **S4** | *UNECE Regulation No. 155 (CSMS)* | 2021 | United Nations Economic Commission for Europe | Cyber Security Management System | Attack surface mitigation, vulnerability management | Threat identification across backend, gateway, and in-vehicle network | **HIGH** |
| **S5** | *AUTOSAR Adaptive Platform: Update and Configuration Management (UCM)* | 2021 | AUTOSAR Development Partnership | Standardized Automotive E/E Architecture | Software Package, UCM Master/Subordinate, Vehicle Package | Multi-ECU update coordination, dependency management, stateful rollback | **HIGH** |
| **S6** | *IEEE-ISTO 6100.1.0.0: Uptane Standard for Design and Implementation* | 2016+ | IEEE / NYU Tandon / Linux Foundation | Compromise-Resilient Automotive OTA Framework | Director & Image Repositories, TUF Metadata, Delegations, Time/Snapshot | Separation of duties, compromise resilience, freeze/replay/rollback defense | **HIGH** |
| **S7** | *IETF RFC 9019 & RFC 9124: A Firmware Update Architecture / Information Model for IoT (SUIT)* | 2021 | Internet Engineering Task Force (IETF) | Constrained Device Secure Firmware Updates | SUIT Manifest, CBOR/COSE, cryptographic envelope | Manifest-driven update verification, device compatibility validation | **HIGH** |
| **B1** | *MCUboot: Secure Bootloader for 32-bit Microcontrollers* | 2020+ | Open Source (Linaro, Nordic, Espressif, Zephyr) | Embedded Secure Boot & Dual-Slot Swap | ARM Cortex-M, RSA/ECDSA/Ed25519, SHA-256, Image Trailer, Swap Scratch | Practical flash memory map, image trailer status flags, anti-rollback security counter | **HIGH** |
| **B2** | *STM32 SBSFU: Secure Boot and Secure Firmware Update (X-CUBE-SBSFU)* | 2022+ | STMicroelectronics | Hardware Root of Trust, Secure Boot on STM32 | STM32F4/G4/H5/H7, MPU/Firewall, CryptoLib, Dual-Image | Internal flash protection, vector table relocation, secure boot execution flow | **HIGH** |

### Stage 1 Summary
- **Total Documents Reviewed**: 14 primary references (5 research papers + 7 international standards/specifications + 2 industry embedded implementations).
- **High-Priority Documents**: 12 (Directly inform architecture, security, memory layout, CAN bus protocols, and validation).
- **Core Research Domains Represented**: Automotive OTA Engineering, In-Vehicle Network Security (CAN/CAN-FD), Embedded Dual-Bank Bootloaders, Cryptographic Verification, Trust Verification Frameworks, Intrusion Detection.
- **Coverage Assessment**: Comprehensive across backend cloud, vehicle gateway, CAN communications, and target ECU bootloader.

---

# 2. DEEP TECHNICAL ANALYSIS OF PROVIDED PAPERS

### Paper P1: AERO (Wei et al., 2026)
1. **Research Problem**: Intermittent energy in energy-harvesting IoT causes frequent power failures during OTA updates. Traditional full-reboot updates incur unacceptable latency/energy, while live updates cause mixed-version execution anomalies.
2. **Motivation**: Maintain execution correctness and task dependency consistency without full-system reboots under severe energy constraints.
3. **Proposed Solution**: A runtime-aware OTA mechanism integrating update tasks into the executing Directed Acyclic Graph (DAG), defining mutually dependent update groups and update-affected blocks.
4. **System Architecture**: Cloud generator $\rightarrow$ Dependency-driven update packets $\rightarrow$ Device task queue $\rightarrow$ Runtime DAG adjustment $\rightarrow$ Unified scheduler.
5. **Hardware Used**: Texas Instruments MSP430FR5994 microcontroller (16-bit RISC, FRAM, ultra-low power).
6. **Software Used**: TI Code Composer Studio (CCS), TI EnergyTrace profiling tool.
7. **Communication Protocol**: Custom lightweight packet format with group bitmap and 2-bit opcode.
8. **OTA Mechanism**: In-band schedulable update tasks executed during runtime idle periods.
9. **Firmware-Update Mechanism**: Task-level replacement and dependency graph rewriting in FRAM.
10. **Security Mechanisms**: Checkpointing in non-volatile memory for recovery; formal security was out of scope.
11. **Cryptographic Algorithms**: Not specified in the paper (focus on real-time scheduling).
12. **Authentication Mechanism**: Not specified in the paper.
13. **Integrity Verification Mechanism**: Task-level checkpoint verification in non-volatile memory.
14. **Secure Boot Mechanism**: Not specified (avoids reboot entirely).
15. **Rollback Mechanism**: Restoration of backed-up DAG edges and non-volatile state checkpoints upon failure.
16. **Failure Recovery Mechanism**: Automatic resume from last consistent task checkpoint upon power restoration.
17. **Performance Metrics**: Update Error Rate (0% vs up to 98.3% for baseline), Update Completion Time, Deadline Miss Rate (DMR).
18. **Experimental Setup**: Standalone profiling on MSP430FR5994 with real-world solar energy traces across 4 benchmarks (Quick Sort, AES, LeNet-5, PPG Heart Rate Monitor).
19. **Results**: Achieved 0% error rate across 6 update scenarios while maintaining competitive DMR.
20. **Limitations**: Lacks cryptographic authentication, digital signatures, and transport security; relies on FRAM architecture.
21. **Future Work**: Multi-node network coordination and distributed updates.
22. **Reusability in Project**: Demonstrates the vital need for atomic update boundaries and state consistency during firmware installation to prevent mixed-version execution errors.

---

### Paper P2: DBCSec (Shen et al., 2025)
1. **Research Problem**: Centralized key distribution gateways create single points of failure, and existing CAN-FD security schemes fail to support realistic DBC-defined multicast communication patterns with low latency.
2. **Motivation**: Create a lightweight, semi-decentralized secure communication mechanism tailored to automotive domain architectures and DBC signal definitions.
3. **Proposed Solution**: DBC-guided ECU grouping, contributory group key generation via 3-layer polynomials (partial, base, full), and authenticated encryption via TinyJAMBU-128.
4. **System Architecture**: Domain Controller (DC) $\rightarrow$ CAN-FD Bus $\rightarrow$ Group Leader ECUs $\rightarrow$ Group Member ECUs.
5. **Hardware Used**: Raspberry Pi 3 Model B V1.2 (1.2 GHz Quad Cortex-A53, 1 GB RAM) as Domain Controller; STM32H743IIT6 (480 MHz ARM Cortex-M7, 2 MB Flash, 1 MB SRAM) as ECUs; MCP2518FD CAN controller + MCP2562FD transceiver for RPi; TPT1051V transceivers for STM32.
6. **Software Used**: Debian GNU/Linux 11 (Bullseye), SocketCAN, STM32CubeH7 HAL, MIRACL cryptographic library, Vector CANoe with CAPL.
7. **Communication Protocol**: CAN 2.0B / CAN-FD @ 500 Kbps (arbitration) up to 5 Mbps (data phase).
8. **OTA Mechanism**: Supports key updates and parameter refreshes over the air.
9. **Firmware-Update Mechanism**: Periodic cryptographic parameter refresh and ECU join/leave management.
10. **Security Mechanisms**: Dolev-Yao threat model mitigation, forward/backward secrecy, replay protection via monotonic counters/timestamps, formal ROM proof.
11. **Cryptographic Algorithms**: TinyJAMBU-128 AEAD (96-bit nonce, 64-bit tag), HMAC-SHA256, SHA-256 KDF, AES-128 OFB, Chebyshev chaotic mappings (128-bit), Shamir's Secret Sharing ($t=3, n=30$), BrainpoolP256r1 ECC, Schnorr signatures, RSA-1024.
12. **Authentication Mechanism**: Two-way challenge-response authentication with mutual random nonces and MACs.
13. **Integrity Verification Mechanism**: TinyJAMBU-128 64-bit authentication tags per frame.
14. **Secure Boot Mechanism**: Hardware Root of Trust / TrustZone reference for key storage.
15. **Rollback Mechanism**: Key revocation and dynamic group restructuring upon node compromise.
16. **Failure Recovery Mechanism**: Automatic group key renegotiation without DC dependency during real-time operation.
17. **Performance Metrics**: Cryptographic computation time (ms), communication overhead (bits/frame), bus load percentage (baseline ~30%, security adds $\le 9.84\%$, total $<40.07\%$), memory footprint (STM32: 452 KB SRAM, RPi: 852 KB).
18. **Experimental Setup**: Physical testbed with 1 RPi 3B and 3 STM32H743IIT6 nodes on a physical CAN-FD bus, evaluated against OpenPilot MQB DBC files.
19. **Results**: EAUT computational cost reduced by 97.89%, KAGA by 99.95%, SCOM by 82.35% compared to prior art; bus load remained under 40.07% (safety threshold <60%).
20. **Limitations**: Does not provide a full binary firmware flashing bootloader; focus is on CAN message security.
21. **Future Work**: Fully decentralized in-vehicle security architectures.
22. **Reusability in Project**: **CRITICAL FOUNDATION**. Direct reuse of the hardware configuration (RPi 3B + STM32 + MCP2515/MCP2518FD + Transceiver), CAN bus wiring, and exact cryptographic execution benchmarks on Cortex-M.

---

### Paper P3: Masquerade Attack Detection in CAN (Marfo et al., 2025)
1. **Research Problem**: Masquerade attacks inject spoofed CAN frames that precisely mirror legitimate message IDs and timing, easily evading conventional threshold- and signature-based IDSs.
2. **Motivation**: Protect safety-critical CAN networks against stealthy message manipulation (e.g., false wheel speeds, rogue steering, brake disablement) using multimodal AI.
3. **Proposed Solution**: A hybrid detection framework combining Message Sequence Graphs (MSGs), shallow graph embeddings (node2vec), and DBC-decoded time-series statistical features (mean, std dev) evaluated via Random Forest.
4. **System Architecture**: CAN Raw Logs $\rightarrow$ DBC Signal Extraction $\rightarrow$ MSG Graph Generator $\rightarrow$ Node Annotation $\rightarrow$ node2vec Embeddings $\rightarrow$ Random Forest Classifier.
5. **Hardware Used**: Intel Core i9-12900HK CPU, NVIDIA RTX 3080 Ti GPU, 32 GB RAM (training/evaluation workstation).
6. **Software Used**: Python 3.8, NetworkX, node2vec, scikit-learn, CAN-D DBC decoder.
7. **Communication Protocol**: CAN 2.0 standard/extended frames (11-bit/29-bit IDs, 8-byte payload).
8. **OTA Mechanism**: Highlights OTA updates as a key external vector that exposes CAN to attack if unauthenticated.
9. **Firmware-Update Mechanism**: Not specified in the paper.
10. **Security Mechanisms**: Anomaly-based intrusion detection, structural graph analysis, temporal signal feature fusion.
11. **Cryptographic Algorithms**: Not specified in the paper (detection focus).
12. **Authentication Mechanism**: Implicit behavioral verification via signal transition sequence and value correlation.
13. **Integrity Verification Mechanism**: Anomaly detection on decoded physical signals (e.g., engine coolant, speedometer).
14. **Secure Boot Mechanism**: Not specified in the paper.
15. **Rollback Mechanism**: Not specified in the paper.
16. **Failure Recovery Mechanism**: Flags malicious frames to trigger vehicle-level safe states.
17. **Performance Metrics**: AUC-ROC (0.99 average across all attacks), Testing Time per Window (TTW: 0.44s to 1.85s), False Positive Rate (FPR $\le 0.04$), False Negative Rate (FNR $\le 0.01$).
18. **Experimental Setup**: Evaluated on the Real ORNL Automotive Dynamometer (ROAD) dataset containing 3.5 hours of physical vehicle CAN captures with 5 masquerade attack scenarios.
19. **Results**: Statistically confirmed superiority (Mann-Whitney U, KS test, $p < 0.05$) over graph-only and time-series-only baselines.
20. **Limitations**: Requires heavy offline training; inference latency (TTW ~0.44s–1.85s) is too slow for sub-millisecond ECU-level blocking; purely observational.
21. **Future Work**: Online edge deployment and lightweight neural architectures.
22. **Reusability in Project**: Informs the threat model: proves why plaintext CAN frames are vulnerable to spoofing, and establishes why ECU-side cryptographic authentication and gateway-level validation are essential during OTA updates.

---

### Paper P4: Trust in Smart Inverters (Dayaratne et al., 2024)
1. **Research Problem**: In distributed energy systems (Virtual Power Plants / DERs), operators lack visibility into whether inverters are running genuine, vulnerability-free firmware or mimicking compliant status.
2. **Motivation**: Provide verifiable, tamper-evident firmware tracking and dynamic trust evaluation without requiring expensive hardware TPMs on every inverter.
3. **Proposed Solution**: A W3C Verifiable Credential (VC) and Decentralized Identifier (DID) framework where manufacturers issue signed `FirmwareVC`s, and inverters maintain verifiable update histories (`InverterVC`).
4. **System Architecture**: Manufacturer $\rightarrow$ Smart Contract / Repository $\rightarrow$ Smart Inverter $\rightarrow$ VPP Operator / Verifier.
5. **Hardware Used**: Evaluated on commodity computing hardware; assumes microcontroller with persistent flash wallet.
6. **Software Used**: Java, Web3.js, Ethereum/Consortium Smart Contracts, JSON-LD, JWT.
7. **Communication Protocol**: REST APIs, HTTPS, IEEE 2030.5 / CSIP application layer.
8. **OTA Mechanism**: Manufacturer publishes update notification and VC; inverter pulls binary, validates binary hash against VC, applies firmware, and obtains updated installation VC via challenge-response.
9. **Firmware-Update Mechanism**: Full image/patch download, cryptographic verification, post-installation proof generation.
10. **Security Mechanisms**: W3C DIDs, asymmetric digital signatures, verifiable credentials, tamper-evident history logs, dynamic trust state machine.
11. **Cryptographic Algorithms**: ECDSA (secp256k1 / secp256r1), SHA-256 hashing.
12. **Authentication Mechanism**: Manufacturer signature verification on update manifests and inverter identity credentials.
13. **Integrity Verification Mechanism**: SHA-256 `binaryHash` comparison between received image and signed VC metadata.
14. **Secure Boot Mechanism**: Root-of-trust bootstrap assumption; manufacturer-verified firmware execution.
15. **Rollback Mechanism**: Anti-downgrade check; devices that fail updates or skip critical CVE patches transition to `Semi-Trust` or `Distrust`.
16. **Failure Recovery Mechanism**: Inverters in `Distrust` state require an authorized factory reset and sequential update re-application to regain `Trustable` status.
17. **Performance Metrics**: DIDdoc generation time (0.0007 ms), VC size (2.3 kB with signature, 1.3 kB payload), VC generation time (1.16 ms), VC verification time (1.04 ms).
18. **Experimental Setup**: Benchmarked generation and verification over 100,000 synthetic VCs and DID documents.
19. **Results**: Sub-millisecond verification with zero trust bottlenecks; effectively isolates outdated or malicious inverters.
20. **Limitations**: Relies on consortium blockchain infrastructure; does not detail low-level microcontroller bootloader flash swap logic.
21. **Future Work**: Integration with Zero-Knowledge Proofs (ZKPs) for private CVE verification.
22. **Reusability in Project**: **DIRECTLY INFORMS BACKEND & MANIFEST DESIGN**. The JSON manifest structure (`version`, `binaryHash`, `signature`, `targetECU`, `releaseDate`) and the 3-state trust cycle model (`Trustable`, `Semi-Trust`, `Distrust`) provide the structure for our Cloud Update Manifest and Gateway Verification Engine.

---

### Paper P5: OTA-Key (Qian Zhang et al., 2024)
1. **Research Problem**: Mass-market IoT devices often use shared hardcoded keys, enabling widespread botnets (e.g., Mirai). Existing unique key provisioning requires bespoke firmware compilation (20+ min/device) or factory re-flashing.
2. **Motivation**: Provide scalable, over-the-air unique key provisioning and atomic key updates without modifying industrial assembly lines or risking bricked devices during power loss.
3. **Proposed Solution**: A two-stage provisioning strategy (burn common firmware + Product Key $\rightarrow$ fetch unique Agent Key + Cloud Key on first boot) with atomic flash memory switching.
4. **System Architecture**: IoT Vendor $\rightarrow$ Device Manufacturer $\rightarrow$ Agent Server $\rightarrow$ IoT Cloud $\rightarrow$ Target Device.
5. **Hardware Used**: STM32F429I-DISC1 (ARM Cortex-M4 @ 180 MHz, 2 MB Flash, 256 KB SRAM); PC Agent Server (Intel Core i5-12490F @ 3.0 GHz, 32 GB RAM); Power-Z power meter.
6. **Software Used**: Windows 10, Python, C/C++, STM32CubeIDE, ProVerif formal verification tool.
7. **Communication Protocol**: TCP/IP, HTTP/MQTT over TLS, direct UART/USB connection.
8. **OTA Mechanism**: Over-the-air key and firmware parameter distribution via an intermediary agent server.
9. **Firmware-Update Mechanism**: Decoupled key updating with redundant flash sectors and atomic commit/rollback.
10. **Security Mechanisms**: Dolev-Yao threat model resistance, formal protocol verification in ProVerif, nonces to prevent replay, HMAC authentication.
11. **Cryptographic Algorithms**: AES-128-CBC encryption, HMAC-SHA256, True Random Number Generation (TRNG).
12. **Authentication Mechanism**: Challenge-response with mutual nonces (`Nonce1`, `Nonce2`, `Nonce3`) and HMAC verification.
13. **Integrity Verification Mechanism**: HMAC-SHA256 verification over encrypted payload.
14. **Secure Boot Mechanism**: Microcontroller boots from dedicated vector table (`0x08000000`), validates key areas in Flash before application jump.
15. **Rollback Mechanism**: Redundant storage partition (Area A and Area B). If update is interrupted, device continues using active key in Area A without interruption.
16. **Failure Recovery Mechanism**: Atomic activation: old key remains active and cloud accepts both keys until the device acknowledges successful write to redundant bank. Power loss disrupts write safely.
17. **Performance Metrics**: Key update time (~10s constant across all firmware sizes 9.68 MB–175.84 MB), power consumption (0.88W baseline vs 0.90W during update, +2.3%), server memory (37.9 MB for 1,000 devices to 434.2 MB for 10,000 devices).
18. **Experimental Setup**: Hardware testing on STM32F429I-DISC1 board and simulated fleets of 1,000 to 10,000 devices in Python with a 5% transmission error injection rate.
19. **Results**: Formal proof in ProVerif confirming secrecy of `PK`, `AK`, and `successTX`. 40x speedup in provisioning time compared to manual industrial methods (55 min vs 2600 min for 1000 devices).
20. **Limitations**: Focuses primarily on cryptographic keys and small parameters rather than multi-megabyte full OS image replacement.
21. **Future Work**: Hardware security module (HSM/PUF) integration.
22. **Reusability in Project**: **DIRECT FLASH PARTITIONING BLUEPRINT**. Exact flash memory sectoring (Vector Table + Active Partition + Redundant Partition + Metadata), atomic update sequencing, power-loss resilience logic, and ProVerif modeling methodology.

---

# 3. CROSS-PAPER COMPARISON AND SYNTHESIS

### 3.1 Comparative Literature Matrix

| Dimension | P1: AERO (2026) | P2: DBCSec (2025) | P3: Masquerade Det. (2025) | P4: Smart Inverters (2024) | P5: OTA-Key (2024) |
|---|---|---|---|---|---|
| **Core Architecture** | Edge node task queue | Domain Controller $\rightarrow$ CAN-FD $\rightarrow$ ECUs | In-vehicle CAN bus monitor | Cloud $\rightarrow$ Inverter $\rightarrow$ VPP Verifier | Cloud $\rightarrow$ Agent $\rightarrow$ MCU Flash |
| **Target Hardware** | TI MSP430FR5994 | RPi 3B + STM32H743IIT6 | Intel i9 + RTX 3080 Ti (Host) | Microcontroller / Smart Inverter | STM32F429I-DISC1 |
| **In-Vehicle Protocol** | SPI / Memory Bus | CAN / CAN-FD (500k–5M) | CAN 2.0 (500 kbps) | REST / Modbus / IEEE 2030.5 | UART / TCP / MQTT |
| **Cryptographic Primitives** | None (Scheduling focus) | TinyJAMBU-128, HMAC-SHA256, Chebyshev, Shamir SS, ECC | None (ML Anomaly Detection) | ECDSA, SHA-256, W3C DID/VC | AES-128-CBC, HMAC-SHA256, TRNG |
| **Authentication** | Not specified | Mutual Challenge-Response + HMAC | Implicit Signal Correlation | Digital Signature on Manifest/VC | 3-way Nonce + HMAC Exchange |
| **Integrity Verification** | Checkpoints | 64-bit TinyJAMBU Tag | Graph / Time-Series Anomaly | SHA-256 `binaryHash` in VC | HMAC-SHA256 over ciphertext |
| **Storage Architecture** | Unified FRAM Task Blocks | Flash + SRAM Buffers | Host RAM | Local Credential Wallet | Split Flash (Area A, Area B, Metadata) |
| **Update Mechanism** | Dynamic DAG Rewrite | Dynamic Key/Group Update | Observational Monitoring | Manifest-driven Pull & Flash | 2-Stage Atomic Flash Sector Swap |
| **Anti-Rollback Defense** | State recovery | Dynamic Group Re-keying | Not specified | Update History & Trust Cycles | Redundant Area Validation |
| **Failure Recovery** | Task-level Resume | Contributory Group Fallback | Alert Generation | Factory Reset + Historical Re-patch | Atomic Retain Old Bank on Error |
| **Primary Limitation** | No cryptographic security | No binary bootloader | High inference latency, offline | Heavy blockchain overhead | Key updates only (not full image) |

### 3.2 Synthesis of Literature Patterns

#### A. Common Approaches Across Literature
1. **Multi-Tier Architectural Separation**: Every robust system separates external communications (Cloud-to-Gateway) from localized execution (Gateway-to-ECU/MCU).
2. **Cryptographic Integrity & Authentication**: Symmetric algorithms (AES, TinyJAMBU) handle high-speed frame data, while asymmetric cryptography (ECDSA, Ed25519) secures manifest authentication and key exchange.
3. **Partition Redundancy for Fault Tolerance**: True fail-safe operation requires dual storage partitions (Active vs Inactive/Redundant) to isolate downloaded payloads until post-verification.
4. **Pre-Boot and Post-Boot Validation**: Verification occurs both prior to flashing (hash and signature) and post-boot (application self-test).

#### B. Technical Divergences
- **Full Image vs Modular Updates**: Systems either overwrite full partitions (MCUboot, OTA-Key) or perform complex live task insertion (AERO). In safety-critical automotive systems, partition-level atomic swapping is preferred due to deterministic verification.
- **Centralized vs Semi-Decentralized Gateways**: P2 (DBCSec) demonstrates that gateway failures can paralyze networks unless ECUs can autonomously execute and verify communications.

#### C. Strongly Supported Techniques for Implementation
- **ECDSA / Ed25519 + SHA-256**: Widely validated across P2, P4, S6, S7, B1 for embedded manifest signing.
- **Dual-Bank (A/B) Flash Partitioning**: Strongly validated in P5, B1, B2 for power-fail atomic switching.
- **Monotonic Anti-Rollback Counters**: Validated in B1, S6, S7 for deterministic downgrade rejection.

#### D. Underexplored Engineering Areas in Literature
- **End-to-End Pipeline Integration on Constrained Hardware**: Most academic papers focus either purely on network cryptography (P2), purely on machine learning detection (P3), purely on high-level credentials (P4), or purely on key management (P5). Very few integrate **Cloud Manifest $\rightarrow$ Gateway Routing $\rightarrow$ CAN Bus Transfer $\rightarrow$ Dual-Bank MCU Bootloader $\rightarrow$ Automatic Rollback** into a single testable physical prototype.

---

# 4. AUTOMOTIVE STANDARDS AND INDUSTRIAL FRAMEWORKS

| Standard / Framework | Core Purpose & Scope | Key Engineering Concepts | Realistic Undergraduate Adaptation |
|---|---|---|---|
| **ISO 24089:2023** | Software update engineering for road vehicles | Software Update Campaigns, Package Verification, Target ECU Compatibility, Safe State Execution, Rollback Handling | Implement structured JSON update packages, target ECU ID matching, pre-installation vehicle state checks (e.g., vehicle halted/simulated Park), and bootloader fallback. |
| **ISO/SAE 21434:2021** | Road vehicles — Cybersecurity engineering | Threat Analysis & Risk Assessment (TARA), Cybersecurity Goals, Attack Surface Identification | Perform a structured STRIDE/TARA threat analysis mapping attack vectors to cryptographic controls and test cases. |
| **UNECE R156 (SUMS)** | Software Update Management System for Type Approval | Software identification via RXSWIN, update integrity, verification of dependencies, audit traceability | Implement an RXSWIN software version identifier in the firmware manifest and maintain a tamper-evident update log on the gateway. |
| **UNECE R155 (CSMS)** | Cybersecurity Management System | Vehicle attack surface mitigation, monitoring, and incident response | Enforce TLS 1.3 on cloud links, CAN frame payload authentication, and secure boot verification. |
| **AUTOSAR UCM** | Update & Configuration Management for Adaptive/Classic Platform | UCM Master (Gateway) coordinates with UCM Subordinates (ECUs) for package transfer, dependency resolution, and multi-ECU rollback | Model the Vehicle Gateway as a simplified UCM Master and the Target ECU as a UCM Subordinate over CAN. |
| **Uptane (IEEE-ISTO 6100.1.0.0)** | Compromise-resilient automotive OTA architecture | Separation of Image Repository (binaries) and Director Repository (targets/manifests); snapshot/timestamp metadata against freeze/replay attacks | Use separate signing keys for the firmware binary and the update manifest; include timestamp and sequence metadata on the FastAPI backend. |
| **IETF SUIT (RFC 9019 / 9124)** | Manifest-based firmware updates for constrained IoT | Canonical binary manifests specifying image size, hash, signature, target hardware component offset, and dependencies | Design a lightweight JSON manifest reflecting the SUIT information model (Component ID, Image Digest, Signature, Min Version). |

> **Compliance Clarification**: This academic project is **inspired by** these international standards and adapts their core technical principles. It does not claim formal organizational certification.

---

# 5. RESEARCH GAP IDENTIFICATION

| Gap ID | Problem Area | Evidence from Literature | Technical Consequence | Project Solution & Realization |
|---|---|---|---|---|
| **GAP 1** | **Fragmented OTA Pipeline Implementation** | Papers focus on isolated sub-problems: P2 on CAN crypto, P3 on IDS, P4 on VPP credentials, P5 on key updates. | Lack of reference implementations demonstrating full-chain integration from Cloud to CAN to Dual-Bank Flash. | Build and evaluate an open, modular 3-tier system: Cloud (FastAPI) $\rightarrow$ Gateway (RPi3B/SocketCAN) $\rightarrow$ ECU (STM32 Custom Bootloader). |
| **GAP 2** | **Cryptographic Overhead on Constrained ECUs** | P2 (Shen et al.) shows general big-number libraries (MIRACL) consume 452 KB SRAM (46.2% of STM32 SRAM). | Resource exhaustion on microcontrollers with limited flash/RAM during signature verification. | Utilize optimized micro-ECC / TinyCrypt / Monocypher implementing Ed25519/ECDSA with minimal RAM overhead (<8 KB). |
| **GAP 3** | **Vulnerability to Power Loss During In-Place Flashing** | Traditional single-bank bootloaders overwrite running code directly; power loss bricks the ECU. | Unrecoverable failures in the field requiring physical bench re-flashing (JTAG/ST-Link). | Implement a true dual-slot A/B flash partitioning scheme with image trailers and atomic boot flags. |
| **GAP 4** | **Inadequate Anti-Rollback & Version Downgrade Defense** | Many IoT systems only check hash equality; attackers replay older, vulnerable authenticated versions. | Device can be downgraded to a version with known exploitable vulnerabilities (e.g., CVEs noted in P4). | Integrate monotonic hardware/flash security counters into the bootloader to reject any image where `Version < Current_Active_Version`. |
| **GAP 5** | **Absence of Post-Boot Functional Health Verification** | Systems mark an update successful immediately upon flashing, before testing if the application runs properly. | "Bootloop" bricking if updated code compiles and passes signature checks but crashes during runtime execution. | Implement a 2-stage commit protocol: bootloader marks slot as `TESTING`; application must execute self-tests and assert a CAN `HEARTBEAT_OK` within $N$ seconds to `CONFIRM` the slot; otherwise, bootloader rolls back on reboot. |
| **GAP 6** | **Lack of In-Vehicle Bus Adaptation for Firmware Chunks** | Standard CAN 2.0B is limited to 8-byte payloads, resulting in high protocol overhead during megabyte transfers. | Long update duration ($T_{update}$) and potential bus starvation for safety-critical messages during OTA. | Implement an optimized ISO-TP (ISO 15765-2) segmentation protocol on CAN 2.0B / CAN-FD with flow control block sizing. |

---

# 6. PROBLEM STATEMENT

### 6.1 Context and Technical Motivation
Modern Electric Vehicles (EVs) are software-defined cyber-physical systems relying on dozens of interconnected Electronic Control Units (ECUs) managing critical subsystems such as the Battery Management System (BMS), Vehicle Control Unit (VCU), and traction inverters. Over-the-Air (OTA) firmware updates are essential for patching vulnerabilities, improving battery efficiency, and deploying functional upgrades without requiring physical dealership recalls. However, enabling remote firmware modification exposes safety-critical in-vehicle networks to severe cybersecurity threats, including malicious firmware injection, man-in-the-middle tampering, replay attacks, and version downgrade attacks. Furthermore, resource-constrained automotive microcontrollers face strict memory and processing limitations, making standard heavy cryptographic protocols impractical. An interrupted update caused by network dropouts or power failure can permanently brick an ECU, leading to catastrophic vehicle immobilization or safety hazards.

### 6.2 Formal Problem Statement
Existing automotive OTA update mechanisms either lack comprehensive end-to-end cryptographic verification across heterogeneous network boundaries or rely on resource-heavy, complex architectures that are difficult to implement and evaluate on resource-constrained embedded microcontrollers. There is an urgent need for a lightweight, fault-tolerant, and secure OTA firmware update architecture that simultaneously guarantees:
1. **End-to-end authenticity and integrity** of firmware binaries from the cloud repository down to the target ECU flash memory;
2. **Robust resistance against rollback, replay, tampering, and spoofing attacks**;
3. **Atomic, power-loss resilient dual-bank (A/B) firmware flashing** with autonomous self-test validation and automated fail-safe rollback;
4. **Low communication and computational overhead** compatible with automotive CAN bus constraints and ARM Cortex-M hardware.

### 6.3 Concise Statements
- **Short Problem Statement (72 words)**: Connected electric vehicles require secure OTA firmware updates to maintain ECU software, but remote updating exposes safety-critical systems to firmware tampering, spoofing, and downgrade attacks. Furthermore, power interruptions during flashing risk permanent ECU failure. This project addresses these challenges by developing a lightweight, end-to-end secure OTA architecture featuring cryptographic manifest verification, dual-bank A/B flash partitioning, anti-rollback protection, and automatic fail-safe recovery over a physical CAN bus.
- **One-Line Problem Statement**: To design, implement, and experimentally evaluate a secure, fault-tolerant OTA firmware update system for automotive ECUs that guarantees cryptographic authenticity, rollback immunity, and power-fail recovery across a CAN network.

---

# 7. FOUR MEASURABLE PROJECT OBJECTIVES

```
+----------------------------------------------------------------------------------------------------+
|                                    FOUR PROJECT OBJECTIVES                                         |
+------------------------------------+---------------------------------------------------------------+
| Objective 1: OTA Architecture      | Design & deploy a 3-tier OTA system (Cloud -> Gateway -> ECU)  |
| Objective 2: Security & Crypto     | Implement manifest signing, ECDSA/Ed25519, SHA-256, Anti-Roll |
| Objective 3: Embedded Reliability  | Develop A/B dual-slot bootloader with self-test & auto-rollback|
| Objective 4: Empirical Evaluation  | Benchmark timings, busload, memory, and 8 attack test cases    |
+------------------------------------+---------------------------------------------------------------+
```

### Objective 1 — Multi-Tier OTA System Architecture
> **To design and implement a scalable, three-tier automotive OTA firmware update architecture comprising a Cloud-based Update Server, a Linux-based Vehicle Gateway (Raspberry Pi 3B), and an Embedded Target ECU (STM32 ARM Cortex-M) interconnected via a physical CAN bus network.**
- **Implementation**: Deploy a FastAPI cloud backend with SQLite/PostgreSQL metadata storage, a Python/SocketCAN gateway client on Raspberry Pi 3B, and a CAN-interfaced STM32 ECU firmware node.
- **Measurement**: Successful transmission of firmware binaries from Cloud to Gateway via HTTPS/MQTT and subsequent transfer to ECU via segmented CAN frames (ISO 15765-2 ISO-TP).
- **Expected Outcome**: An end-to-end operational hardware-in-the-loop OTA pipeline capable of delivering firmware packages across heterogeneous networks.

### Objective 2 — End-to-End Cryptographic Security & Anti-Rollback Protection
> **To implement an end-to-end cryptographic verification and version control mechanism utilizing digital signatures (ECDSA/Ed25519), cryptographic hashing (SHA-256), transport security (TLS 1.3), and monotonic security counters to guarantee firmware authenticity, integrity, and immunity to downgrade/replay attacks.**
- **Implementation**: Implement an offline firmware signing utility (generating signed JSON manifests containing binary hashes, version numbers, and target ECU IDs) and embed public-key verification algorithms into the STM32 bootloader.
- **Measurement**: Zero acceptance of tampered binaries, unsigned payloads, forged keys, or older firmware versions ($Version_{new} \le Version_{active}$).
- **Expected Outcome**: 100% detection and rejection rate for unauthorized, altered, or replayed firmware packages at both Gateway and ECU verification stages.

### Objective 3 — Fault-Tolerant A/B Bootloader & Autonomous Rollback Engine
> **To develop a robust, dual-partition (A/B) flash bootloader for the target STM32 ECU that provides power-loss-resilient atomic firmware execution, post-boot application health verification, and autonomous fail-safe rollback to the last known good image upon boot failure.**
- **Implementation**: Segment STM32 internal Flash memory into Bootloader, Slot A (Active), Slot B (Candidate/Update), and Metadata/Trailer areas. Implement bootloader state machine logic (`UNTESTED`, `TESTING`, `CONFIRMED`, `ROLLBACK`) coupled with an application-level watchdog/self-test confirmation routine.
- **Measurement**: Execution recovery time ($T_{rollback}$) following forced power disconnects or watchdog timeouts during installation.
- **Expected Outcome**: 0% ECU bricking rate under simulated power/network failure during flashing; automatic fallback to valid active partition within $<500\text{ ms}$.

### Objective 4 — Quantitative Performance and Cybersecurity Attack Evaluation
> **To rigorously benchmark the computational overhead, memory utilization, CAN busload impact, update latency, and attack resilience of the proposed OTA framework under real-world vehicle bus conditions and simulated cyberattacks.**
- **Implementation**: Instrument the testbed to capture $T_{download}$, $T_{verify}$, $T_{flash}$, $T_{reboot}$, Flash/SRAM consumption, CAN busload utilization across different baud rates (250k–1M), and execute 8 structured attack test cases (tampering, fake signature, downgrade, replay, MITM, power cut, bus flooding, corrupted header).
- **Measurement**: Millisecond-accurate execution timing, byte-accurate memory map profiling, busload percentage ($<40\%$), and categorical attack rejection rate ($100\%$).
- **Expected Outcome**: Comprehensive empirical dataset and comparative literature analysis proving the feasibility, security, and low overhead of the architecture for automotive deployment.

---

# 8. PROPOSED SYSTEM ARCHITECTURE & DATA FLOW

### 8.1 High-Level Architecture Diagram

```
+-----------------------------------------------------------------------------------------+
|                                    OTA CLOUD BACKEND                                    |
|                                                                                         |
|  +--------------------+     +---------------------+     +----------------------------+  |
|  | Firmware Registry  |     | Device / Fleet DB   |     | Signing Utility (Private)  |  |
|  | Binary Storage     |     | Vehicle & ECU State |     | ECDSA / Ed25519 Signer     |  |
|  +---------+----------+     +----------+----------+     +-------------+--------------+  |
|            |                           |                              |                 |
|            +---------------------------+------------------------------+                 |
|                                        |                                                |
|                            [ REST API / MQTT Broker ]                                   |
+----------------------------------------+------------------------------------------------+
                                         |
                                         | HTTPS (TLS 1.3) / MQTTS
                                         v
+-----------------------------------------------------------------------------------------+
|                              VEHICLE GATEWAY (Raspberry Pi 3B)                          |
|                                                                                         |
|  +--------------------+     +---------------------+     +----------------------------+  |
|  | OTA Client Daemon  |     | Manifest Verifier   |     | Update Campaign Manager    |  |
|  | (Download Manager) |     | (Tier-1 Signature)  |     | (Target ECU Coordinator)   |  |
|  +---------+----------+     +----------+----------+     +-------------+--------------+  |
|            |                           |                              |                 |
|            +---------------------------+------------------------------+                 |
|                                        |                                                |
|                         [ SocketCAN & ISO-TP Driver ]                                   |
|                                        |                                                |
|                   Hardware: MCP2515 / MCP2518FD SPI CAN HAT                             |
+----------------------------------------+------------------------------------------------+
                                         |
                                         | Differential CAN Bus (CAN_H / CAN_L @ 500 kbps)
                                         v
+-----------------------------------------------------------------------------------------+
|                               TARGET ECU (STM32 ARM Cortex-M)                           |
|                                                                                         |
|   Hardware: On-chip CAN Peripheral + SN65HVD230 / TPT1051V Transceiver                  |
|                                                                                         |
|   +---------------------------------------------------------------------------------+   |
|   |                       SECURE BOOTLOADER (Protected Flash)                       |   |
|   |  - Hardware Root of Trust / Option Bytes Check                                  |   |
|   |  - Monotonic Version Counter Check (Anti-Rollback)                              |   |
|   |  - SHA-256 Digest Calculation & Cryptographic Signature Verification (Tier-2)   |   |
|   |  - Boot State Machine & Image Trailer Flag Evaluation                           |   |
|   +----------------------------------------+----------------------------------------+   |
|                                            |                                            |
|                    +-----------------------+-----------------------+                    |
|                    v                                               v                    |
|   +---------------------------------+             +---------------------------------+   |
|   |         FIRMWARE SLOT A         |             |         FIRMWARE SLOT B         |   |
|   |         (Active Image)          |             |       (Candidate Update)        |   |
|   |  • VCU / BMS Control Logic      |             |  • New Firmware Binary          |   |
|   |  • Diagnostic CAN Handler       |             |  • Awaiting Validation / Trial  |   |
|   |  • Self-Test & Health Monitor   |             |  • Staged Flash Area            |   |
|   +---------------------------------+             +---------------------------------+   |
+-----------------------------------------------------------------------------------------+
```

### 8.2 End-to-End Sequence and Data Flow

```
Cloud Backend               Vehicle Gateway (RPi)               Target ECU (STM32)
      |                               |                                 |
      | 1. Publish Campaign/Manifest  |                                 |
      |------------------------------>|                                 |
      |                               | 2. Verify Manifest Signature    |
      |                               |    & Target ECU Compatibility   |
      |                               |                                 |
      | 3. Download Binary Chunk (TLS)|                                 |
      |<=============================>|                                 |
      |                               | 4. Compute Binary SHA-256       |
      |                               |    & Match Manifest Hash        |
      |                               |                                 |
      |                               | 5. Initiate CAN Session (UDS)   |
      |                               |-------------------------------->|
      |                               |                                 | 6. Check Safety State
      |                               |                                 |    (Vehicle Parked/Safe)
      |                               | 7. Session Positive Response    |
      |                               |<--------------------------------|
      |                               |                                 |
      |                               | 8. Transmit Manifest + Chunks   |
      |                               |    via ISO-TP Block Transfer    |
      |                               |================================>| 9. Write to Inactive
      |                               |                                 |    Slot (Slot B)
      |                               | 10. Transfer Complete Ack       |
      |                               |<--------------------------------|
      |                               |                                 |
      |                               | 11. Command Installation/Reset  |
      |                               |-------------------------------->|
      |                               |                                 | 12. Soft Reset ->
      |                               |                                 |     Enter Bootloader
      |                               |                                 | 13. Check Anti-Rollback
      |                               |                                 |     Version > Active
      |                               |                                 | 14. Compute SHA-256
      |                               |                                 | 15. Verify Digital Sig
      |                               |                                 |     (Tier-2 Verification)
      |                               |                                 | 16. Mark Slot B "TESTING"
      |                               |                                 | 17. Jump to Slot B
      |                               |                                 | 18. App Runs Self-Test
      |                               |                                 |     (BMS/VCU checks)
      |                               | 19. Send "HEALTH_OK" Heartbeat  |
      |                               |<--------------------------------| 20. Mark Slot B
      |                               |                                 |     "CONFIRMED"
      | 21. Report Campaign Success   |                                 |
      |<------------------------------|                                 |
```

---

# 9. RECOMMENDED HARDWARE & SOFTWARE SPECIFICATIONS

### 9.1 Hardware Bill of Materials (BOM)

| Component | Recommended Device | Key Specifications | Role in Prototype | Justification & Literature Grounding |
|---|---|---|---|---|
| **Vehicle Gateway** | **Raspberry Pi 3 Model B** | Broadcom BCM2837 64-bit Quad Cortex-A53 @ 1.2 GHz, 1 GB LPDDR2, Wi-Fi, Ethernet | Telematics Control Unit (TCU) / Gateway | Directly validated in P2 (Shen et al., TDSC 2025) as automotive domain controller; runs Linux SocketCAN natively. |
| **CAN Interface (GW)** | **MCP2515 CAN HAT / Module** (or MCP2518FD) | Standalone CAN Controller with SPI interface, 8-byte buffer, 16 MHz crystal, 1 Mbps CAN 2.0B | RPi SPI-to-CAN bridge | Standard automotive prototyping transceiver supported natively by Linux kernel `mcp251x` driver. |
| **Target ECU** | **STM32F407VGT6** (or STM32G474 / STM32H563 / STM32F429) | ARM Cortex-M4 @ 168 MHz, 1024 KB Flash (Dual-Bank capable), 192 KB SRAM, on-chip bxCAN controller | Simulated VCU / BMS Target ECU | Widely available, high community support, large flash for A/B slots; matches architecture evaluated in P2 and P5. |
| **CAN Transceiver (ECU)** | **SN65HVD230** (or TPT1051V) | 3.3V CAN transceiver, up to 1 Mbps, high ESD protection, low standby current | Physical CAN Bus Transceiver for STM32 | Operates at 3.3V logic matching STM32 I/O without level shifters; proven automotive reliability. |
| **CAN Bus Medium** | **Shielded Twisted Pair (120 $\Omega$)** | Standard differential pair with $120\ \Omega$ termination resistors at each bus endpoint | Physical Layer Bus | Conforms to ISO 11898-2 physical layer standard. |
| **Debug / Programmer** | **ST-LINK V2 / V3** | SWD / JTAG hardware debugger and flash programming interface | Development & Profiling | Used for initial bootloader flash and non-intrusive runtime debugging. |

### 9.2 Software Stack

```
+---------------------------------------------------------------------------------------------------+
|                                      SOFTWARE STACK LAYERS                                        |
+------------------+--------------------------------------------------------------------------------+
| Layer            | Technologies & Tools                                                           |
+------------------+--------------------------------------------------------------------------------+
| Cloud Backend    | Python 3.10+, FastAPI, Pydantic, Uvicorn, Mosquitto MQTT Broker, SQLite/Postgres |
| Security Utilities| OpenSSL 3.0, cryptography (Python), tinycrypt / micro-ecc / Monocypher (C)      |
| Gateway Software | Raspberry Pi OS (Debian Linux), Python 3.9+, python-can, can-utils, SocketCAN  |
| ECU Firmware     | C (C99), STM32CubeIDE, GCC ARM Embedded Toolchain, STM32Cube HAL, CMSIS        |
| ECU Bootloader   | Custom Dual-Slot A/B Secure Bootloader (Inspired by MCUboot / STM32 SBSFU)    |
+------------------+--------------------------------------------------------------------------------+
```

---

# 10. DETAILED FLASH MEMORY LAYOUT & A/B DUAL-BANK DESIGN

### 10.1 STM32 1024 KB Flash Allocation Map

```
Flash Address Range          Size     Sector/Bank    Content / Purpose
+--------------------------+--------+--------------+---------------------------------------------+
| 0x0800 0000 - 0x0800 7FFF|  32 KB | Sector 0-1   | SECURE BOOTLOADER (Write-Protected)         |
|                          |        |              | • Hardware vector table & reset handler     |
|                          |        |              | • Crypto engine (SHA-256, ECDSA/Ed25519)    |
|                          |        |              | • CAN flashing driver & state machine       |
+--------------------------+--------+--------------+---------------------------------------------+
| 0x0800 8000 - 0x0800 BFFF|  16 KB | Sector 2     | SYSTEM METADATA & SECURITY COUNTERS         |
|                          |        |              | • Monotonic version counter (Anti-Rollback) |
|                          |        |              | • Boot state flags & active slot pointer    |
|                          |        |              | • Factory root public key (Root of Trust)   |
+--------------------------+--------+--------------+---------------------------------------------+
| 0x0800 C000 - 0x0800 FFFF|  16 KB | Sector 3     | SHARED CAN SCRATCH & DGN BUFFER             |
|                          |        |              | • ISO-TP multi-frame reassembly buffer      |
+--------------------------+--------+--------------+---------------------------------------------+
| 0x0801 0000 - 0x0807 FFFF| 448 KB | Sector 4-7   | FIRMWARE SLOT A (Primary Bank)              |
|                          |        |              | • Application Image A (Header + Vector + Code)
|                          |        |              | • Active executable slot in default state   |
+--------------------------+--------+--------------+---------------------------------------------+
| 0x0808 0000 - 0x080E FFFF| 448 KB | Sector 8-11  | FIRMWARE SLOT B (Secondary/Candidate Bank)  |
|                          |        |              | • Application Image B (Header + Vector + Code)
|                          |        |              | • Destination for incoming OTA chunks       |
+--------------------------+--------+--------------+---------------------------------------------+
| 0x080F 0000 - 0x080F FFFF|  64 KB | Sector 11    | SLOT TRAILER & AUDIT LOG                    |
|                          |        |              | • Slot A / Slot B verification status flags |
|                          |        |              | • Installation history timestamp log        |
+--------------------------+--------+--------------+---------------------------------------------+
```

### 10.2 Firmware Binary Header Structure (Embedded Image Header)
Each firmware image generated by the build toolchain is prepended with a canonical 256-byte header:

```c
typedef struct __attribute__((packed)) {
    uint32_t magic_number;        // 0x53454355 ("SECU")
    uint32_t header_version;      // Header structure format version (e.g., 0x00010000)
    uint32_t image_size;          // Binary payload size in bytes (excluding header)
    uint32_t firmware_version;    // Monotonic integer: Major(8).Minor(8).Patch(8).Build(8)
    uint32_t security_counter;    // Hardware security counter value (Anti-Rollback enforcement)
    uint32_t target_ecu_id;       // Target hardware ID (e.g., 0x00000001 for VCU)
    uint8_t  sha256_digest[32];   // SHA-256 cryptographic hash of the image binary
    uint8_t  signature[64];       // ECDSA P-256 (r, s) or Ed25519 digital signature
    uint8_t  reserved[136];       // Padding to align header to 256 bytes
} firmware_header_t;
```

---

# 11. SECURITY THREAT MODEL & MITIGATION MATRIX

```
Threat -> TARA Impact -> Cryptographic Requirement -> Technical Control -> Verification Test
```

| Threat ID | Threat Name | STRIDE Category | Attack Vector & Description | Potential Impact | Security Mechanism | Validation Test Case |
|---|---|---|---|---|---|---|
| **T1** | **Firmware Tampering** | Tampering | Attacker intercepts CAN frames or gateway storage and modifies binary instructions (e.g., disables battery over-voltage cutoff). | Critical: Uncontrolled vehicle acceleration, BMS thermal runaway, vehicle crash. | SHA-256 Hashing + Asymmetric Signature (ECDSA/Ed25519) verified by ECU bootloader. | **Test 2**: Flip random bits in binary payload; verify ECU rejects image with `ERR_HASH_MISMATCH`. |
| **T2** | **Fake Firmware Injection** | Spoofing | Rogue entity impersonates Cloud Server or Gateway to push malicious firmware. | Critical: Complete arbitrary code execution and unauthorized ECU takeover. | Asymmetric Signature verified against manufacturer Public Key embedded in write-protected Flash. | **Test 3**: Sign payload with unauthorized private key; verify ECU rejects with `ERR_SIG_INVALID`. |
| **T3** | **Replay Attack** | Repudiation / Tampering | Attacker captures a valid older update transmission and replays it over the CAN bus. | High: Overwrites newer secure firmware with an older version. | Monotonic security counters + Nonce-based session handshake in CAN protocol. | **Test 4a**: Replay identical previous valid CAN frame sequence; verify rejection due to stale nonce/counter. |
| **T4** | **Firmware Downgrade (Rollback)** | Elevation of Privilege | Attacker installs an older legitimate firmware containing known unpatched CVE vulnerabilities. | High: Re-introduces known exploits to gain persistent backdoors. | Hardware Anti-Rollback check: Bootloader requires $Version_{new} > Version_{active}$ and $Counter_{new} \ge Counter_{stored}$. | **Test 4b**: Attempt flashing v1.0 on an ECU currently running v2.0; verify rejection with `ERR_VERSION_DOWNGRADE`. |
| **T5** | **Man-in-the-Middle (MITM)** | Information Disclosure / Tampering | Eavesdropping and spoofing on Cloud-to-Gateway cellular/Wi-Fi link. | High: Interception of fleet metadata or delivery of poisoned manifests. | TLS 1.3 encryption with Mutual Certificate Authentication (mTLS) between Cloud and Gateway. | **Test 5**: Intercept and alter cloud payload using proxy; verify Gateway drops connection on TLS MAC failure. |
| **T6** | **Compromised Vehicle Gateway** | Elevation of Privilege | Attacker compromises Linux OS on Gateway (e.g., via infotainment exploit) to push corrupt payloads to CAN. | High: Malicious payloads broadcast across safety-critical in-vehicle buses. | **ECU-Side Zero-Trust Verification**: Gateway is untrusted; ECU independently verifies hash and signature in bootloader. | **Test 6**: Modify binary stored on Gateway filesystem; verify STM32 bootloader detects corruption and aborts. |
| **T7** | **Power Failure During Flashing** | Denial of Service | Vehicle battery disconnects or ignition turns off midway through erasing or writing flash sectors. | Critical: Bricked ECU, unbootable vehicle, dead bus. | **Dual-Bank A/B Flash Layout**: Active bank is untouched until new bank is completely written and verified. | **Test 7**: Hard power disconnect at 50% flash progress; reboot and verify ECU boots previous valid image from Slot A in $<300\text{ ms}$. |
| **T8** | **Network Dropout During Download** | Denial of Service | Wi-Fi/Cellular connectivity drops midway through multi-megabyte binary download. | Medium: Partial file occupies memory; system halts. | Resumable chunked downloads with HTTP Range headers + SHA-256 chunk validation on Gateway. | **Test 8**: Sever Wi-Fi during download; reconnect and verify Gateway resumes from last valid chunk. |
| **T9** | **CAN Bus Denial of Service (Flooding)** | Denial of Service | Malicious node floods CAN bus with dominant identifier frames (0x000) during firmware transfer. | High: Starves flashing protocol and delays safety-critical messages. | Rate limiting, flow-control timeouts, and high-priority flashing arbitration IDs; fallback to safe state. | **Test 9**: Inject 100% busload background traffic; verify bootloader handles frame timeouts cleanly without freezing. |
| **T10** | **Post-Boot Runtime Crash (Bad Update)** | Safety Hazard | Firmware passes static cryptographic checks but contains a fatal runtime bug (infinite loop, hard fault). | Critical: ECU crashes during driving; vehicle loses critical functions. | **Autonomous 2-Stage Commit**: Bootloader marks slot `TESTING`; app must assert `HEARTBEAT_OK` within timeout, else auto-rollback. | **Test 10**: Flash an image configured to trigger a hard fault; verify bootloader automatically resets to Slot A. |

---

# 12. FAILURE RECOVERY & BOOTLOADER STATE MACHINE

```
                       [ POWER ON / RESET ]
                                 |
                                 v
                     +-----------------------+
                     | Read Active Slot &    |
                     | Security Counter      |
                     +-----------+-----------+
                                 |
               +-----------------+-----------------+
               |                                   |
               v (Slot B marked PENDING)           v (Normal Boot)
     +-------------------+               +-------------------+
     | Validate Slot B   |               | Validate Active   |
     | Check Version     |               | Slot (Slot A)     |
     | Check SHA-256     |               | Verify Hash       |
     | Verify Signature  |               +---------+---------+
     +---------+---------+                         |
               |                                   | (Valid)
      +--------+--------+                          v
      |                 |                +-------------------+
      v (Valid)         v (Invalid)      | Boot Active Slot  |
+------------+   +--------------+        +-------------------+
| Mark Slot B|   | Mark Slot B  |                  |
| "TESTING"  |   | "REJECTED"   |                  v
+-----+------+   +-------+------+        [ APP RUNNING OK ]
      |                  |
      v                  v
+------------+   +--------------+
| Boot Slot B|   | Boot Last    |
+-----+------+   | Valid Slot A |
      |          +--------------+
      | (App runs self-test)
      |
      +------> [ Health Check Passed? ]
                     |          |
            (YES)    |          | (NO / Watchdog Reset)
                     v          v
              +------------+  +-------------------+
              | Mark Slot B|  | Mark Slot B       |
              | "CONFIRMED"|  | "FAILED"          |
              +------------+  | Rollback to Slot A|
                     |        +-------------------+
                     v                  |
             [ UPDATE SUCCESS ]         v
                                 [ ROLLBACK RESTORED ]
```

---

# 13. EXPERIMENTAL TESTING & ATTACK EVALUATION PLAN

### 13.1 Experimental Test Suite Matrix

| Test ID | Test Scenario Name | Objective Tested | Experimental Injection Procedure | Expected System Behavior | Success Criteria |
|---|---|---|---|---|---|
| **TC-01** | **Normal End-to-End OTA Update** | Obj 1, 2, 3 | Push valid v2.0 firmware from Cloud. Gateway downloads, verifies, and flashes STM32 Slot B over CAN. | ECU verifies image, reboots into Slot B, passes self-test, commits image, and reports v2.0. | Successful boot of v2.0; Slot B marked `CONFIRMED`; active version updated in flash. |
| **TC-02** | **Firmware Binary Tampering** | Obj 2 | Inject single-byte and multi-byte modifications into the `.bin` payload stored on the Gateway prior to CAN transmission. | ECU bootloader calculates SHA-256 digest, detects mismatch against header, and aborts flash commit. | Flashing aborted; error code `ERR_INTEGRITY_FAIL` transmitted; ECU remains on Slot A. |
| **TC-03** | **Unauthorized Signature Injection** | Obj 2 | Sign a valid firmware binary using a rogue/attacker ECDSA private key not present in the ECU trust store. | ECU bootloader executes public key signature check, fails authentication, and rejects image. | Flashing aborted; error code `ERR_AUTH_FAIL` transmitted; Slot B marked invalid. |
| **TC-04** | **Firmware Version Downgrade Attempt** | Obj 2 | Attempt to push authenticated v1.0 image to an ECU currently running authenticated v2.0. | ECU bootloader compares header version against flash security counter ($1 < 2$) and drops payload. | Rejection before writing flash; error code `ERR_DOWNGRADE_ATTEMPT` transmitted. |
| **TC-05** | **Replay Attack Simulation** | Obj 2 | Capture CAN frames of a previous successful update and replay them verbatim on the CAN bus. | Session handshake fails due to expired session token / invalid sequence nonce. | Replayed frames discarded; ECU operational state uninterrupted. |
| **TC-06** | **Power Interruption During Flashing** | Obj 3 | Cut 3.3V power to STM32 at 25%, 50%, and 75% progress of flash erase/write operations. | Inactive bank (Slot B) remains partially written; Slot A remains pristine. On reboot, ECU boots Slot A. | ECU boots Slot A in $<300\text{ ms}$; zero bricking across 20 consecutive power-cut trials. |
| **TC-07** | **Network Dropout During Transfer** | Obj 1, 3 | Disconnect Ethernet/Wi-Fi cable during cloud-to-gateway download and CAN cable during gateway-to-ECU transfer. | System detects socket/CAN timeout, purges unverified temporary buffers, and resets to idle. | No corrupted state saved; system successfully retries when connection is restored. |
| **TC-08** | **Post-Update Runtime Self-Test Failure** | Obj 3 | Flash a firmware image that passes signature verification but contains a deliberate infinite loop or crash in self-test. | Watchdog timer triggers reset; bootloader detects `TESTING` flag without `CONFIRMED`, triggers rollback to Slot A. | Automated rollback to Slot A within $<1.5\text{ s}$; system remains fully operational. |

---

# 14. QUANTITATIVE PERFORMANCE EVALUATION FRAMEWORK

### 14.1 Defined Metrics and Mathematical Formulations

1. **Total Update Latency ($T_{update}$)**:
   $$T_{update} = T_{download} + T_{verify\_gw} + T_{can\_transfer} + T_{verify\_ecu} + T_{flash} + T_{reboot\_test}$$
   - $T_{download}$: Time to transfer binary from Cloud to Gateway over HTTPS (seconds).
   - $T_{verify\_gw}$: Time for Gateway to verify manifest signature and SHA-256 digest (milliseconds).
   - $T_{can\_transfer}$: Time to stream segmented payload over CAN bus via ISO-TP (seconds).
   - $T_{verify\_ecu}$: Time for STM32 bootloader to compute SHA-256 and verify ECDSA signature (milliseconds).
   - $T_{flash}$: Time to write binary chunks into STM32 internal Flash memory sectors (seconds).
   - $T_{reboot\_test}$: Time from soft reset to self-test pass and confirmation flag assertion (milliseconds).

2. **Rollback Recovery Latency ($T_{rollback}$)**:
   $$T_{rollback} = T_{fault\_detect} + T_{reset} + T_{slot\_switch} + T_{boot\_slotA}$$

3. **Communication Overhead Ratio ($\eta_{comm}$)**:
   $$\eta_{comm} = \frac{\text{Protocol Header Bytes} + \text{Manifest Bytes} + \text{CAN Framing Overhead}}{\text{Raw Binary Size}} \times 100\%$$

4. **Reliability Rate ($R_{ota}$)**:
   $$R_{ota} = \left( \frac{N_{successful\_updates}}{N_{total\_attempts}} \right) \times 100\%$$

### 14.2 Proposed Experimental Results Table Template
*(To be populated with empirical measurements during Stage 12 testing)*

| Evaluation Metric | Parameter / Condition | Target Baseline | Measured Prototype Value | Unit |
|---|---|---|---|---|
| **Cloud Download Time ($T_{download}$)** | 256 KB Binary @ 10 Mbps Wi-Fi | $< 2.0$ | *[Measured]* | seconds |
| **Gateway Verification Time ($T_{verify\_gw}$)** | SHA-256 + ECDSA P-256 on RPi 3B | $< 50$ | *[Measured]* | ms |
| **CAN Bus Transfer Time ($T_{can}$)** | 256 KB Binary @ 500 kbps (ISO-TP) | $< 15.0$ | *[Measured]* | seconds |
| **ECU SHA-256 Computation Time** | 256 KB @ 168 MHz Cortex-M4 | $< 150$ | *[Measured]* | ms |
| **ECU ECDSA Verification Time** | secp256r1 @ 168 MHz Cortex-M4 | $< 350$ | *[Measured]* | ms |
| **Flash Sector Erase & Write Time** | 256 KB Flash Write on STM32 | $< 3.5$ | *[Measured]* | seconds |
| **Total Update Time ($T_{update}$)** | End-to-End Pipeline | $< 25.0$ | *[Measured]* | seconds |
| **Rollback Execution Time ($T_{rollback}$)** | Watchdog Timeout to Slot A Boot | $< 1.0$ | *[Measured]* | seconds |
| **Bootloader Memory Footprint** | Flash Space Occupied | $< 32$ | *[Measured]* | KB |
| **Bootloader SRAM Footprint** | Peak RAM during Verification | $< 8$ | *[Measured]* | KB |
| **CAN Busload Increase during OTA** | Measured on 500 kbps Physical Bus | $< 35\%$ | *[Measured]* | % |
| **Attack Detection & Rejection Rate** | Across 8 Attack Test Cases ($N=50$ each) | $100\%$ | *[Measured]* | % |
| **Power-Loss Recovery Success Rate** | 20 Disconnect Trials during Flash Write | $100\%$ | *[Measured]* | % |

---

# 15. PROJECT WORK BREAKDOWN & TIMELINE (18-WEEK GANTT PLAN)

```
Week  1 -  2: [Phase 1: Requirements & Literature Survey]
Week  3 -  4: [Phase 2: Threat Modeling & Security Specification]
Week  5 -  6: [Phase 3: Backend & Firmware Signing Tool Development]
Week  7 -  8: [Phase 4: STM32 Dual-Bank Bootloader Core Implementation]
Week  9 - 10: [Phase 5: Embedded Cryptographic Verification & Anti-Rollback]
Week 11 - 12: [Phase 6: Gateway Software & CAN ISO-TP Communication]
Week 13 - 14: [Phase 7: End-to-End OTA Pipeline Integration]
Week 15 - 16: [Phase 8: Security & Attack Simulation Testing]
Week 17:      [Phase 9: Performance Benchmarking & Busload Analysis]
Week 18:      [Phase 10: Final Documentation, Report & Viva Preparation]
```

### Milestone Schedule
- **Milestone 1 (Week 2)**: Complete literature synthesis and formal requirements sign-off.
- **Milestone 2 (Week 4)**: TARA threat model and flash memory architecture finalized.
- **Milestone 3 (Week 8)**: Custom A/B bootloader operating reliably via local UART/SWD.
- **Milestone 4 (Week 10)**: Cryptographic signature verification and anti-rollback verified on STM32.
- **Milestone 5 (Week 12)**: Gateway SocketCAN and ISO-TP transfer streaming frames to STM32.
- **Milestone 6 (Week 14)**: Full end-to-end OTA update working from Cloud UI to STM32 Flash.
- **Milestone 7 (Week 16)**: All 8 security attack test cases passed with 100% rejection rate.
- **Milestone 8 (Week 17)**: Performance timing and busload data collected across all baud rates.
- **Milestone 9 (Week 18)**: Final project thesis, demonstration video, and viva defense slides complete.

---

# 16. RESEARCH CONTRIBUTION & SCOPE BOUNDARIES

### 16.1 Realistic Academic Contributions
1. **Physical Hardware-in-the-Loop Demonstration**: A fully functional, low-cost automotive OTA testbed integrating Cloud, Linux Gateway, CAN bus, and ARM Cortex-M microcontrollers.
2. **Zero-Trust Multi-Tier Cryptographic Architecture**: Independent dual-stage verification ensuring that gateway compromise cannot compromise target ECU firmware integrity.
3. **Deterministic Dual-Bank Power-Fail Resilient Bootloader**: Practical, open-source C implementation of an A/B bootloader with monotonic security counters and autonomous watchdog rollback.
4. **Empirical Benchmarking of Automotive OTA**: Real-world measurements of cryptographic latency, CAN busload impacts, and attack resilience under ISO 24089 / ISO/SAE 21434 inspired principles.

### 16.2 Out-of-Scope (What NOT to Implement)
- **Real High-Voltage EV Inverter / Battery Switching**: High-voltage hazards ($>400\text{V}$) are avoided; a low-voltage ($3.3\text{V}$ logic) VCU/BMS simulator is used.
- **Full AUTOSAR Classic / Adaptive Software Stack**: Implementing commercial AUTOSAR (Vector/EB) requires proprietary licenses ($>\$50\text{k}$); project implements AUTOSAR UCM *concepts* in lightweight C/Python.
- **Hardware Security Module (HSM) Silicon Integration**: Dedicated hardware secure elements (e.g., AURIX HSM) are substituted with ARM Cortex-M internal flash write protection, option bytes, and software crypto libraries.
- **Full Uptane Multi-Repository Cloud Infrastructure**: Complex multi-signature delegations are streamlined into a secure single-origin manifest model with independent verification tiers.

---

# 17. COMPREHENSIVE VIVA AND DEFENSE PREPARATION GUIDE

### Key Questions and Technical Answers for Project Defense

#### Q1: Why is TLS alone insufficient for securing automotive OTA updates?
> **Answer**: TLS only secures data in transit across the communication channel between the Cloud and the Gateway. If the Gateway is compromised (e.g., via infotainment vulnerability or physical OBD access), or if the Cloud server is breached, an attacker could stream malicious binaries over a perfectly valid TLS link. End-to-end digital signatures (ECDSA/Ed25519) ensure that the target ECU independently verifies the origin and integrity of the binary using an embedded public key (Hardware Root of Trust), irrespective of the transmission channel.

#### Q2: How does the system prevent a firmware downgrade attack?
> **Answer**: Every firmware header contains a monotonically increasing version number and security counter. The target ECU's bootloader stores the active version in protected flash memory. During pre-boot verification, the bootloader enforces the rule $Version_{candidate} > Version_{active}$. If an attacker captures a validly signed older firmware image and attempts to replay it, the bootloader detects that the version number is not greater than the stored active counter and rejects the update before modifying the active execution slot.

#### Q3: What happens if power is abruptly lost during firmware flashing?
> **Answer**: The system uses a Dual-Bank (A/B) flash architecture. The currently running application resides in Slot A. Incoming firmware chunks are written strictly into the inactive Slot B. The active partition is never modified during flashing. If power cuts out midway through erasing or writing Slot B, the bootloader reboots, checks the image trailer of Slot B, identifies it as incomplete/invalid, and immediately branches back to the untouched, valid image in Slot A in $<300\text{ ms}$, preventing ECU bricking.

#### Q4: Why use Raspberry Pi and STM32 instead of two ESP32 modules?
> **Answer**: While ESP32 is suitable for generic IoT, automotive electrical/electronic (E/E) architectures use distinct functional tiers: a high-performance Telematics Control Unit (TCU) running Linux/SocketCAN and safety-critical deeply embedded ECUs running real-time C on ARM Cortex-M. Using a Raspberry Pi 3B (Linux/SocketCAN) and an STM32 (ARM Cortex-M bare-metal C) faithfully replicates production automotive domain architectures and allows realistic evaluation of CAN bus constraints, memory layouts, and bootloader mechanics.

#### Q5: What is the difference between SOTA and FOTA?
> **Answer**: **SOTA (Software Over-the-Air)** typically refers to updating high-level application software, navigation maps, or infotainment apps running on an operating system (Linux/Android). **FOTA (Firmware Over-the-Air)** refers to replacing the underlying compiled bare-metal or RTOS binary image in the flash memory of deeply embedded microcontrollers controlling physical vehicle actuators (VCU, BMS, Inverter, Braking). This project implements true FOTA.

---
*Blueprint verified against all provided literature and automotive cybersecurity standards.*


---

# 18. SOFTWARE-FIRST ADAPTATION: RASPBERRY PI + ESP32 + DUAL OLED TESTBED

> **Scope Revision Note:** To enable rapid, software-focused prototyping without external CAN transceivers, motor drivers, or physical sensors, the prototype testbed is adapted to use **1× Raspberry Pi**, **2–3× ESP32 DevKits**, **1× 1.3" I2C OLED**, and **1× 0.9" I2C OLED**, communicating over a **Software-Defined IP/Wi-Fi Vehicle Bus**.

### 18.1 Adapted Hardware Inventory & Role Assignment

| Component | Qty | Assigned Role | Interface / Display |
|---|---|---|---|
| **PC / Workstation** | 1 | **Cloud OTA Backend & Virtual EV Simulator** | FastAPI + WebSocket Dashboard (`:8000`) |
| **Raspberry Pi** | 1 | **Vehicle Gateway / TCU (Central Gateway)** | **1.3" OLED (I2C)** — Instrument Cluster & OTA Progress |
| **ESP32 #1** | 1 | **Target ECU 1: Virtual BMS** | **0.9" OLED (I2C)** — Active Slot (`ota_0`/`ota_1`), Version, SoC, Health |
| **ESP32 #2** | 1 | **Target ECU 2: Virtual Inverter / Motor** | Onboard LED (GPIO 2) + Serial/HTTP Telemetry |
| **ESP32 #3** *(optional)* | 1 | **Target ECU 3 (Body)** or **Rogue Attacker Node** | Multi-ECU rollout or unauthorized OTA injection demo |

### 18.2 ESP32 Dual-Bank A/B Flash Partition Table (`partitions.csv`)

```csv
# Name,   Type, SubType, Offset,   Size
nvs,      data, nvs,     0x9000,   0x5000
otadata,  data, ota,     0xe000,   0x2000
phy_init, data, phy,     0x10000,  0x1000
ota_0,    app,  ota_0,   0x20000,  0x180000
ota_1,    app,  ota_1,   0x1A0000, 0x180000
```

- **Dual-Bank Execution:** `ota_0` (1.5 MB) and `ota_1` (1.5 MB) alternate as active/candidate slots managed by `otadata`.
- **Anti-Rollback:** Monotonic `security_counter` persisted in `nvs` (or eFuse in production) ensures `candidate_counter > active_counter`.
- **Cryptographic Verification:** ECDSA P-256 + SHA-256 verified independently at both the **Raspberry Pi Gateway** and the **ESP32 Target ECU** (`mbedTLS`).
- **Automated Rollback:** ESP32 bootloader (`CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`) boots new firmware in `ESP_OTA_IMG_PENDING_VERIFY` state; if the 10-second self-test fails or the Watchdog triggers, it automatically reverts to the prior slot.

### 18.3 Project Directory Structure

- `cloud_server/` — FastAPI OTA Control Plane, ECDSA P-256 signing utility, and Web EV Simulator UI.
- `rpi_gateway/` — Raspberry Pi Gateway service, ISO 24089 precondition gate, local HTTP staging server, and 1.3" OLED driver.
- `esp32_ecu/` — PlatformIO / Arduino-ESP32 firmware with A/B OTA, mbedTLS ECDSA verification, NVS anti-rollback, self-test, and 0.9" OLED driver.
