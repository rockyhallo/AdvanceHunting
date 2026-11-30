# Module 7 — Automotive & Industrial Systems

## Why it matters
Here, exploits move steel: steering, brakes, valves, motors. These systems were
designed for **safety** (random failures) far more than **security** (intelligent
adversaries), and they stay in service for 10–30 years.

## Concepts

### CAN bus in 5 minutes
- Broadcast bus, no source address, **no authentication**, no encryption.
- Messages: 11/29-bit ID (also priority) + up to 8 bytes (64 in CAN FD).
- Any node can send any ID → spoofing is trivial once you're on the bus.
- Diagnostics run over **UDS (ISO 14229)** on CAN (ISO-TP): read/write memory, flash ECUs, "SecurityAccess" seed/key (service `0x27`).
- Defenses: gateways segmenting buses, **AUTOSAR SecOC** (truncated MACs + freshness counters), intrusion detection (Embedsys #115: *Defending CAN buses against attacks*).

### Industrial (ICS/OT)
- PLCs run ladder logic; protocols like Modbus/TCP, S7comm, DNP3 historically had no auth.
- Standards: **IEC 62443** (component & system security levels).

## Diagrams & algorithms

### Figure 7.1: Classic CAN 2.0A data frame

```text
 ┌───┬─────────────┬───┬───┬───┬──────┬──────────────────┬─────────┬───┬───┬───┬─────────┐
 │SOF│ Identifier  │RTR│IDE│r0 │ DLC  │   Data 0–8 bytes │  CRC-15 │CRC│ACK│ACK│   EOF   │
 │ 1 │   11 bits   │ 1 │ 1 │ 1 │4 bits│     0–64 bits    │ 15 bits │del│ 1 │del│ 7 bits  │
 └───┴─────────────┴───┴───┴───┴──────┴──────────────────┴─────────┴───┴───┴───┴─────────┘
       ▲ lower ID = higher priority (arbitration)
       ✗ no source address   ✗ no authentication   ✗ no encryption
       → any node that can transmit can impersonate any other node
```

### Figure 7.2: Segmented vehicle architecture with a security gateway

```mermaid
flowchart LR
    subgraph EXT["External interfaces (untrusted)"]
        CELL[Cellular / telematics]
        WIFI[Wi-Fi / Bluetooth]
        OBD[OBD-II port]
    end
    subgraph INFO["Infotainment domain"]
        IVI[Head unit / IVI]
    end
    subgraph GW["Central gateway"]
        G[Firewall rules:<br/>allow-list of IDs per direction,<br/>rate limits, UDS session control,<br/>IDS logging]
    end
    subgraph SAFE["Powertrain & chassis (safety-critical)"]
        ECU1[Engine ECU]
        ECU2[Brake ECU]
        ECU3[Steering ECU]
    end
    CELL --> IVI
    WIFI --> IVI
    IVI --> G
    OBD --> G
    G -- "SecOC-authenticated frames only" --> ECU1
    G --> ECU2
    G --> ECU3
```

### Figure 7.3: Jeep Cherokee (2015) attack chain

```mermaid
flowchart LR
    A[Attacker on<br/>Sprint cellular network] -->|"D-Bus service<br/>open on port 6667"| B[Uconnect head unit<br/>OMAP chip: code execution]
    B -->|"reflash V850 CAN controller<br/>(no signature check)"| C[V850 now sends<br/>arbitrary CAN frames]
    C -->|"CAN-C bus,<br/>no authentication"| D[ECUs accept spoofed<br/>diagnostic & control messages]
    D --> E([Steering at low speed, brakes,<br/>transmission, wipers, radio])
    style B fill:#fff3e0
    style C fill:#fdecea,stroke:#c62828
```

### Figure 7.4: UDS SecurityAccess (service 0x27), weak vs. strong

```mermaid
sequenceDiagram
    participant T as Tester (OBD tool)
    participant E as ECU
    T->>E: 10 03 (DiagnosticSessionControl: extended)
    T->>E: 27 01 (requestSeed)
    E-->>T: 67 01 + seed (e.g. 4 bytes)
    Note over T: key = f(seed)
    T->>E: 27 02 + key (sendKey)
    alt key correct
        E-->>T: 67 02 (unlocked → read/write memory, reflash)
    else wrong
        E-->>T: 7F 27 35 (invalidKey), delay after N tries
    end
    Note over T,E: WEAK: f = fixed XOR/shift in every car → reversed once from firmware<br/>STRONG: key = CMAC(per-ECU key, seed) or signed challenge from backend
```

### Algorithm 7.1: Finding which CAN ID controls a function (bit-diffing)

```text
FIND_CONTROL_ID(bus, action):
    baseline = capture(bus, 10 s)                  # no interaction
    active   = capture(bus, 10 s, while doing action e.g. pressing "unlock")
    for id in ids(active):
        changed = bytes that vary in active[id] but are constant in baseline[id]
        if changed: candidates.add(id, changed)
    for (id, byte) in candidates:                  # confirm by replay on a bench
        replay(active frames for id) → observe action?
    return confirmed (id, byte, value)
```

### Algorithm 7.2: AUTOSAR SecOC message authentication

```text
SENDER(id, payload):
    fv  = ++freshness_counter[id]                    # monotonic, synchronised
    mac = truncate( CMAC_AES128(K_id, id ‖ payload ‖ fv), 24–64 bits )
    send(id, payload ‖ trunc(fv) ‖ mac)

RECEIVER(id, payload, fv_trunc, mac):
    fv = reconstruct(fv_trunc, last_accepted_fv[id])
    if fv <= last_accepted_fv[id]: drop               # replay
    if mac != truncate(CMAC_AES128(K_id, id ‖ payload ‖ fv)): drop   # spoof
    last_accepted_fv[id] = fv; accept
```

## Real-world case studies

### 1. Jeep Cherokee remote hack (Miller & Valasek, 2015)
Over the cellular network, they reached the Uconnect head unit (D-Bus port open on
the Sprint network), reflashed the head unit's V850 CAN controller firmware (no
signature check), and sent CAN messages to control steering (at low speed), brakes
and transmission. Result: **1.4 million vehicles recalled**.
**Root causes chain:** exposed service → no firmware signing on the bridge chip → no segmentation/authentication on CAN.

### 2. Hacking a VW Golf power-steering ECU (Embedsys #85, four parts)
Extract the ECU firmware (via its debug/flash interface), reverse engineer the
TriCore code to find calibration tables and checksums, patch, and **flash it back**
— here, to enable lane-assist steering for openpilot.
**Lesson:** checksums ≠ signatures. If an ECU accepts any firmware with a valid
CRC, anyone with OBD access can change safety-relevant behaviour.

### 3. Hyundai IVI custom firmware (greenluigi1, 2022; Embedsys #110)
Firmware update encryption/signing relied on keys that were publicly documented
example keys → custom firmware on the head unit. See Module 5.

### 4. Volvo CAN & diagnostics RE, BMW gear selector (Embedsys #106, #107)
Sniff the bus while operating controls, diff captures, map IDs to functions — the
standard methodology for both car hackers and IDS designers.

### 5. Siemens S7-1500 root-of-trust flaw (Red Balloon, 2023; Embedsys #135)
Hardware boot flaw allowing modified firmware on PLCs (Module 5). With 100+ models
affected and no fix for installed units, mitigation fell back to physical access control.

### 6. Stuxnet (2010) & TRITON/TRISIS (2017)
- **Stuxnet** reprogrammed Siemens S7-300 PLCs controlling Iranian centrifuges while replaying normal values to operators — the PLC accepted unauthenticated logic downloads.
- **TRITON** targeted Schneider Triconex *safety* controllers at a petrochemical plant, using a zero-day in the firmware to install a RAT — the first malware aimed at a Safety Instrumented System. It was discovered because a bug tripped the plant into safe shutdown.

## Hands-on (on a bench, never on a road vehicle)

```bash
# Virtual CAN for practice — no hardware needed
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan && sudo ip link set up vcan0
# ICSim (Craig Smith) simulates a dashboard + controls on vcan0
./icsim vcan0 &  ./controls vcan0 &
candump -l vcan0                 # capture while pressing "unlock"
cansniffer -c vcan0              # watch changing bytes per ID
canplayer -I candump-*.log       # replay attack
cansend vcan0 19B#00000E000000   # (example) inject a door-unlock frame
```

Exercise: **threat-model a CAN ECU** (e.g. electronic parking brake). List entry
points (OBD-II, telematics, IVI, sensors), which IDs it trusts, what UDS services are
exposed, and propose SecOC + gateway rules + signed flashing.

## Defender's checklist
- [ ] Network segmentation: gateway ECU filters between infotainment/telematics and powertrain/chassis.
- [ ] SecOC (MAC + freshness) on safety-relevant messages.
- [ ] ECU reflashing requires **signed** images; UDS SecurityAccess uses strong, per-ECU keys (not a static XOR).
- [ ] Remote-facing services minimized; telematics → vehicle bus treated as an untrusted boundary.
- [ ] Compliance: **ISO/SAE 21434** and **UNECE R155/R156** (cyber security & software update management) for vehicles; **IEC 62443** for industrial.

## Quiz
1. Why is CAN spoofing trivial?
2. What's the difference between an ECU validating a checksum and a signature?
3. How was TRITON discovered?

<details><summary>Answers</summary>

1. CAN frames carry no sender authentication; any node can transmit any ID.
2. Anyone can compute a checksum after modifying firmware; only the key holder can produce a valid signature.
3. A flaw in the malware caused the safety controller to trip into a safe shutdown, prompting investigation.
</details>

## Further reading
- *Hacking a VW Golf Power Steering ECU* (Embedsys #85)
- *Hacking a Hyundai in-vehicle infotainment system* (Embedsys #110)
- *Defending CAN buses against attacks* (Embedsys #115)
- Miller & Valasek, *Remote Exploitation of an Unaltered Passenger Vehicle* (2015)
