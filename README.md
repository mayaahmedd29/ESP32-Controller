# ESP32 Smart Wi-Fi Controller

## CSEN B403 – Course Project

**Team Number: 21**

**Team Members:**
- Maya Ahmed — 22002501 — ROBO
- Nada Mohamed — 22002517 — ROBO
- Rodaina Mohamed — 22002530 — ROBO

---

## 1. Project Overview

This project implements a smart control system using an ESP32-WROOM-32 microcontroller programmed with MicroPython.

The ESP32 creates its own WPA2-protected Wi-Fi access point named `CN-Team01` and runs a lightweight HTTP server. Authorized devices can connect to the network and access the web-based dashboard through:

**http://192.168.4.1/**

The dashboard allows users to:
- Switch the onboard LED ON and OFF.
- Monitor the touch sensor counter.
- View connected devices and their access permissions.
- Observe communication response time.

The system supports multiple connected devices, with dashboard information synchronized through periodic HTTP requests.

## 2. Hardware and Software Requirements

### Hardware
- ESP32-WROOM-32 development board
- LED connected to GPIO 2
- Touch sensor input connected to the configured touch GPIO (GPIO 4 in the project setup)
- Jumper wires
- Conductive material for touch detection

### Software
- MicroPython 1.29.0
- Thonny IDE
- Python
- HTML, CSS and JavaScript
- HTTP and JSON communication

## 3. Repository Structure

```text
ESP32-Controller/
│
├── esp32/
│   ├── main.py
│   ├── app.py
│   ├── dashboard.html
│   └── config.py
│
├── tools/
│   ├── sim.py
│   └── test_api.sh
│
├── .gitignore
└── README.md
```

### File Description

| File | Description |
|---|---|
| `main.py` | Initializes the Wi-Fi access point, hardware components and TCP server. |
| `app.py` | Handles HTTP requests, API routing, access control and responses. |
| `dashboard.html` | Provides the web-based user interface. |
| `config.py` | Contains network settings, MAC allowlist and touch sensor configuration. |
| `tools/sim.py` | Runs a laptop-based simulator for testing server logic. |
| `tools/test_api.sh` | Contains API tests using curl. |

## 4. Network Configuration

The ESP32 operates as a Wi-Fi access point.

| Parameter | Configuration |
|---|---|
| Network SSID | CN-Team01 |
| IP Address | 192.168.4.1 |
| Subnet | 255.255.255.0 |
| HTTP Port | 80 |
| Security | WPA2-PSK |
| Protocol | HTTP over TCP |

The ESP32 provides its own local network, so an external router or internet connection is not required.

## 5. System Architecture

The project consists of four main layers:

**1. Wi-Fi Access Point**

The ESP32 creates a WPA2-protected wireless network using MicroPython's `network.WLAN(AP_IF)` interface.

**2. TCP Server**

A TCP socket listens on port 80. The server accepts incoming connections and passes them to the application layer for processing.

**3. HTTP Application Layer**

The application handles incoming requests, checks device authorization, processes API commands and generates HTTP responses.

**4. Web Dashboard**

The dashboard communicates with the ESP32 using JavaScript Fetch API requests and displays the current system status.

## 6. Main System Features

### 6.1 LED Control

Users can control the LED through two dashboard buttons:

- **Power ON:** Activates the LED.
- **Power OFF:** Deactivates the LED.

The LED is controlled through GPIO 2.

### 6.2 Touch Sensor Monitoring

The ESP32 reads the touch sensor and establishes a baseline using 20 initial readings.

A touch is detected when the sensor reading deviates from the baseline by more than the configured threshold.

The counter increases only when the sensor changes from an untouched state to a touched state. This prevents continuous counting while the sensor remains activated.

### 6.3 Connected Device Monitoring

The dashboard displays:
- Connected device MAC addresses.
- Assigned IP addresses when available.
- Whether each device is authorized.

The ESP32 obtains connected station information through its access point interface.

### 6.4 Multiple Device Synchronization

Multiple authorized devices can connect to the ESP32 access point simultaneously.

Each dashboard periodically requests the latest system status. Consequently, changes made from one device become visible on the other connected dashboards after their next refresh.

The dashboard uses a 500 ms polling interval.

## 7. HTTP API

The system provides the following endpoints:

| Method | Endpoint | Function |
|---|---|---|
| GET | `/` | Loads the web dashboard. |
| GET | `/api/status` | Returns LED state and touch count. |
| GET | `/api/clients` | Returns connected device information. |
| POST | `/api/led` | Changes the LED state. |

### API Response Codes

| Status Code | Description |
|---|---|
| 200 | Request successful. |
| 400 | Invalid JSON body or invalid LED state. |
| 403 | Device is not authorized. |
| 404 | Requested endpoint does not exist. |

### Example LED Request

```json
{
  "state": "on"
}
```

The API accepts `on` and `off` as valid LED states.

## 8. Access Control

The system implements MAC-address-based access control.

Every incoming request is checked against the configured MAC allowlist.

- Authorized devices can access the dashboard and API.
- Unauthorized devices receive an HTTP 403 Forbidden response.
- The forbidden page displays the detected MAC address to help with device registration.

The server also records request information in the serial console, including the access decision, IP address, MAC address, requested path and HTTP status code.

### Security Limitations

MAC filtering is an identification mechanism, not strong authentication.

The main limitations are:

1. **MAC spoofing:** An attacker may imitate an authorized MAC address.
2. **Randomized MAC addresses:** Devices using randomized addresses may need their network privacy settings adjusted.
3. **Manual registration:** New devices must be added to the allowlist manually.
4. **Unencrypted HTTP:** Dashboard and API traffic are not protected by HTTPS.
5. **Credential exposure:** Network passwords should not be published in a public repository or reused elsewhere.

The WPA2 network password provides the primary network-level access protection.

## 9. Testing and Verification

The system was tested on the physical ESP32 board and through API requests.

The following functional tests were completed:

| Test | Result |
|---|---|
| ESP32 Wi-Fi access point initialization | Passed |
| Dashboard accessibility | Passed |
| LED ON/OFF control | Passed |
| Touch sensor detection and counting | Passed |
| Multiple device connections | Passed |
| Synchronization between connected devices | Passed |
| Authorized device access | Passed |
| Unauthorized device access restriction | Passed |
| Invalid JSON request handling | Passed |
| Unknown endpoint handling | Passed |
| ESP32 restart and recovery | Passed |
| Automatic startup after power reconnection | Passed |
| Recovery after an incomplete HTTP request | Passed |

### API Testing

The following responses were verified:

- `GET /api/status` returned HTTP 200 with system status in JSON format.
- `GET /api/clients` returned HTTP 200 with connected device information.
- A valid LED control request returned HTTP 200.
- An invalid JSON request returned HTTP 400.
- An unknown endpoint returned HTTP 404.
- An unauthorized device received HTTP 403.

### Performance Testing

Latency and touch-response measurements were conducted to evaluate the responsiveness of the system.

The performance evaluation considers:
- HTTP request-response time (RTT).
- Touch sensor response time.
- System responsiveness during operation.

The measured numerical results and measurement methodology should be presented in the final project report.

No long-duration stability or maximum-client-capacity measurements are claimed in this README.

## 10. Design Limitations and Future Improvements

Although the system meets its main functional requirements, several improvements are possible:

- Introduce stronger user authentication instead of relying only on MAC filtering.
- Implement HTTPS or another secure communication mechanism.
- Improve MAC-to-IP mapping reliability.
- Add request body size limits and stronger input validation.
- Improve server handling to support more simultaneous requests.
- Optimize dashboard polling to reduce unnecessary network traffic.
- Calibrate the touch sensor dynamically to accommodate environmental changes.
- Conduct long-duration stability and maximum-client-capacity testing.
- Add detailed performance measurements and graphical analysis.

## 11. Conclusion

The project demonstrates the implementation of an ESP32-based smart control system using MicroPython and a web-based dashboard.

It combines wireless networking, TCP/IP communication, HTTP request handling, JSON APIs, hardware control and device access restrictions in one integrated system.

The completed implementation successfully demonstrates remote LED control, touch sensor monitoring, multiple-device connectivity, dashboard synchronization and automatic startup after power reconnection.

## 12. AI Assistance

An AI language model was used as an assistance tool during code development and documentation preparation. The team reviewed and tested the implementation and is responsible for understanding and explaining the project functionality.
