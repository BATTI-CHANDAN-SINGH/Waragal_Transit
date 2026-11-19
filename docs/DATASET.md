# AI Transportation System — Dataset & GTFS Specifications

## 1. Overview
The AI Transportation System integrates two complementary data streams:
1. **Official TGSRTC GTFS Feed:** Authentic General Transit Feed Specification timetable files published by Telangana State Road Transport Corporation.
2. **Warangal Tri-City Transit Corridor Dataset:** A curated, high-fidelity transit model representing major passenger transit arteries across the Kazipet – Hanamkonda – Warangal tri-city urban area with authentic Telangana TS03 fleet registrations.

---

## 2. Official TGSRTC Open Data GTFS Feed

**Dataset Location:** `../Project/Telangana_opendata_gtfs_TGSRTC_26_June_2026`  
**Data Integrity Status:** Validated & Ingested into SQLite Database.

| GTFS File | File Size | Description | Records Ingested |
|---|---|---|---|
| `routes.txt` | 31.5 KB | Bus transit routes across Telangana | 1,501 routes |
| `stops.txt` | 464.4 KB | Geographic coordinates & names of stops | 4,709 stops |
| `trips.txt` | 1.75 MB | Service schedules and headsigns | 1,500 trips |
| `stop_times.txt` | 32.6 MB | Stop sequence arrival & departure timetables | 41,776 stop times |
| `calendar.txt` | 128 B | Service day calendar schedules (`MTWTFSS`) | Ingested |
| `agency.txt` | 160 B | Agency metadata (TGSRTC) | Ingested |

---

## 3. Warangal Tri-City Transit Corridor Dataset

Because the statewide TGSRTC GTFS feed primarily covers greater Hyderabad and inter-district trunk highways (the nearest feed stop being Bachannapet ~62 km from Warangal), a dedicated local transit model was engineered for Warangal's urban tri-city corridor.

### 3.1 Curated Transit Stops
| Stop ID | Stop Name | Latitude | Longitude | Landmark Profile |
|---|---|---|---|---|
| `WGL_KZP_RLY` | Kazipet Railway Junction | 17.9785 | 79.5186 | Railway junction, high boarding volume |
| `WGL_NIT_MAIN` | NIT Warangal Main Gate | 17.9837 | 79.5310 | Academic zone & student commute hub |
| `WGL_SUBEDARI` | Subedari Bus Stop | 17.9942 | 79.5518 | Collectorate office, district courts |
| `WGL_HNK_BS` | Hanamkonda Bus Station (HBS) | 18.0073 | 79.5639 | Central TGSRTC terminal, 12 platforms |
| `WGL_BHADRAKALI` | Bhadrakali Temple Arch | 18.0016 | 79.5760 | Historic temple and lake precinct |
| `WGL_MULUGU_X` | Mulugu X Road | 18.0125 | 79.5850 | Highway interchange towards Mulugu |
| `WGL_KU_GATE` | Kakatiya University 1st Gate | 18.0264 | 79.5936 | University student campus entrance |
| `WGL_MGM_HOSP` | MGM Hospital Circle | 17.9984 | 79.5976 | Major district hospital & health corridor |
| `WGL_STN_MAIN` | Warangal Railway Station | 17.9698 | 79.6052 | Warangal central railway station |
| `WGL_FORT` | Fort Warangal Historical Gate | 17.9543 | 79.6174 | Archaeological site & southern terminus |

### 3.2 Curated Transit Routes
1. **WGL-101 (Tri-City Express):** Kazipet Junction ↔ Warangal Station via NIT, Subedari, Hanamkonda, MGM Hospital.
2. **WGL-102 (Kakatiya University Link):** Kazipet Junction ↔ Kakatiya University via NIT, Subedari, HBS, Mulugu X Road.
3. **WGL-103 (Fort Warangal Feeder):** Hanamkonda Bus Station ↔ Fort Warangal via MGM & Warangal Station.
4. **WGL-104 (Heritage Circular):** Kazipet ↔ Bhadrakali Temple ↔ MGM ↔ Warangal Station ↔ Fort Warangal.

### 3.3 Active Fleet (TS03 Registration)
*TS03 is the official Regional Transport Authority code for Warangal district.*
- `TS03-Z-101`: Assigned to Route WGL-101 (Capacity: 50 seats)
- `TS03-Z-102`: Assigned to Route WGL-101 (Capacity: 45 seats)
- `TS03-Z-201`: Assigned to Route WGL-102 (Capacity: 50 seats)
- `TS03-Z-202`: Assigned to Route WGL-102 (Capacity: 42 seats)
- `TS03-Z-301`: Assigned to Route WGL-103 (Capacity: 50 seats)
- `TS03-Z-401`: Assigned to Route WGL-104 (Capacity: 45 seats)

---

## 4. Data Provenance & Ethical Disclosure

1. **Static vs Live Data:** GTFS represents planned timetables, not live vehicle telemetry or GPS positions. Timetables are never presented to passengers as real-time tracking.
2. **Occupancy Observations:** In the absence of live physical smart-card / ticket-machine streams from TGSRTC, occupancy events are simulated through a calibrated ticket-machine simulator and stored in a transparent ledger labeled `SIMULATED_TICKET_MACHINE`.
3. **ML Predictions:** Machine learning predictions are explicitly marked with `ML_SIMULATION_CALIBRATED` and confidence scores to maintain passenger trust.
