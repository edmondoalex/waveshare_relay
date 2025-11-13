# Waveshare RTU-over-TCP Relay (Custom Component) – v0.6.0

    - **Protocollo selezionabile**: RTU su TCP (rtuovertcp) o Modbus TCP (MBAP)
- Fino a **30 relay** / **30 ingressi**
- Switch con stato dal **Binary Sensor “Stato relay i”**
- Wrapper compat per tutte le firme `pymodbus` 2.x/3.x

## Se la connessione fallisce
- Verifica IP/porta del dispositivo e che sia raggiungibile dalla rete di Home Assistant
- Se usi un **convertitore RS485↔Ethernet**, controlla la porta server (alcuni usano **8899** o **8234**, non 502)
- Scegli il **protocollo** corretto:
  - *RTU su TCP* se il convertitore incapsula pacchetti RTU nel TCP
  - *Modbus TCP* se la scheda parla Modbus TCP nativo (MBAP)
