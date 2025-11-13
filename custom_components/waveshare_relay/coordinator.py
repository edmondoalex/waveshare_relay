from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta
from typing import Any, Optional, Tuple, Callable

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ConnectionException

from .const import (
    CONF_PROTOCOL,
    PROTOCOL_RTU_OVER_TCP,
    PROTOCOL_TCP,
)

_LOGGER = logging.getLogger(__name__)

# ---- compat framer: gestisce pymodbus >=3.6 e versioni precedenti ----
_FRAMER: Optional[Tuple[str, object]] = None
try:
    from pymodbus.framer import FramerType  # >= 3.6
    _FRAMER = ("enum", FramerType.RTU)
except Exception:
    try:
        from pymodbus.framer.rtu_framer import ModbusRtuFramer  # < 3.6
        _FRAMER = ("class", ModbusRtuFramer)
    except Exception:
        _FRAMER = None
# ----------------------------------------------------------------------


class WaveshareHub:
    """
    Hub Modbus con connessione PERSISTENTE + lock + pacing + retry.
    NON chiude la connessione ad ogni operazione; la ricrea solo quando serve.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        host: str,
        port: int,
        timeout: float,
        unit_id: int,
        protocol: str | None,
        min_interval: float = 0.2,  # 200 ms tra richieste
    ) -> None:
        self.hass = hass
        self.host = host
        self.port = port
        self.timeout = timeout
        self.unit_id = unit_id
        self.protocol = protocol or PROTOCOL_TCP

        # crea il client iniziale con o senza framer RTU-over-TCP
        self._client = self._build_client()
        self._lock = asyncio.Lock()
        self._min_interval = min_interval
        self._last_ts = 0.0

        _LOGGER.debug(
            "WaveshareHub init host=%s port=%s unit=%s protocol=%s",
            host, port, unit_id, self.protocol
        )

    # ---------- connessione ----------
    def _build_client(self) -> ModbusTcpClient:
        if self.protocol == PROTOCOL_RTU_OVER_TCP and _FRAMER:
            # RTU-over-TCP
            if _FRAMER[0] == "enum":
                return ModbusTcpClient(host=self.host, port=self.port, timeout=self.timeout, framer=_FRAMER[1])
            else:
                return ModbusTcpClient(host=self.host, port=self.port, timeout=self.timeout, framer=_FRAMER[1])
        # TCP “puro”
        return ModbusTcpClient(host=self.host, port=self.port, timeout=self.timeout)

    def _ensure_connected(self) -> ModbusTcpClient:
        c = self._client
        if not getattr(c, "connected", False) or getattr(c, "socket", None) is None:
            try:
                c.close()
            except Exception:
                pass
            ok = c.connect()
            if not ok:
                raise ConnectionException(f"Connessione Modbus fallita verso {self.host}:{self.port}")
        return c

    async def async_connect(self) -> bool:
        """Assicura la connessione (senza chiuderla)."""
        try:
            await self.hass.async_add_executor_job(self._ensure_connected)
            return True
        except Exception as e:
            _LOGGER.error("Connessione fallita verso %s:%s: %s", self.host, self.port, e)
            return False

    async def async_close(self) -> None:
        """Chiudi la connessione allo shutdown/unload dell’integrazione."""
        try:
            await self.hass.async_add_executor_job(self._client.close)
        except Exception:
            pass

    async def _pace(self) -> None:
        """Rate-limit: garantisce un intervallo minimo tra richieste."""
        now = time.monotonic()
        wait = self._min_interval - (now - self._last_ts)
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_ts = time.monotonic()

    async def _with_retry(
        self,
        func: Callable[..., Any],
        *args,
        retries: int = 2,
        base_delay: float = 0.15,
        **kwargs,
    ):
        """Retry con backoff + reconnect forzato su errori di connessione."""
        last_exc: Optional[Exception] = None
        for attempt in range(retries + 1):
            try:
                self._ensure_connected()
                return await self.hass.async_add_executor_job(func, *args, **kwargs)
            except (ConnectionException, OSError, AttributeError) as e:
                # AttributeError: 'NoneType' object has no attribute 'recv' → socket None
                last_exc = e
                _LOGGER.debug("Modbus op fallita (tentativo %s/%s): %r", attempt + 1, retries + 1, e)
                # chiudi l’attuale client, ricrealo e ritenta
                try:
                    self._client.close()
                except Exception:
                    pass
                self._client = self._build_client()
                if attempt < retries:
                    await asyncio.sleep(base_delay * (2 ** attempt))
            except Exception as e:
                last_exc = e
                break
        assert last_exc is not None
        raise last_exc

    # ---------- compat firme pymodbus ----------
    def _call_read_coils(self, address: int, count: int):
        c = self._ensure_connected()
        for kwargs in (
            dict(address=address, count=count, unit=self.unit_id),
            dict(address=address, count=count, slave=self.unit_id),
            dict(address=address, count=count),
        ):
            try:
                return c.read_coils(**kwargs)
            except TypeError:
                continue
        for args in ((address, count, self.unit_id), (address, count)):
            try:
                return c.read_coils(*args)
            except TypeError:
                continue
        raise TypeError("read_coils: nessuna firma compatibile trovata")

    def _call_read_discrete_inputs(self, address: int, count: int):
        c = self._ensure_connected()
        for kwargs in (
            dict(address=address, count=count, unit=self.unit_id),
            dict(address=address, count=count, slave=self.unit_id),
            dict(address=address, count=count),
        ):
            try:
                return c.read_discrete_inputs(**kwargs)
            except TypeError:
                continue
        for args in ((address, count, self.unit_id), (address, count)):
            try:
                return c.read_discrete_inputs(*args)
            except TypeError:
                continue
        raise TypeError("read_discrete_inputs: nessuna firma compatibile trovata")

    def _call_write_coil(self, address: int, value: bool):
        c = self._ensure_connected()
        for kwargs in (
            dict(address=address, value=value, unit=self.unit_id),
            dict(address=address, value=value, slave=self.unit_id),
            dict(address=address, value=value),
        ):
            try:
                return c.write_coil(**kwargs)
            except TypeError:
                continue
        for args in ((address, value, self.unit_id), (address, value)):
            try:
                return c.write_coil(*args)
            except TypeError:
                continue
        raise TypeError("write_coil: nessuna firma compatibile trovata")

    # ---------- API async serializzate ----------
    async def read_coils(self, address: int, count: int):
        async with self._lock:
            await self._pace()
            return await self._with_retry(self._call_read_coils, address, count)

    async def read_discrete_inputs(self, address: int, count: int):
        async with self._lock:
            await self._pace()
            return await self._with_retry(self._call_read_discrete_inputs, address, count)

    async def write_coil(self, address: int, value: bool):
        async with self._lock:
            await self._pace()
            return await self._with_retry(self._call_write_coil, address, value)

    async def write_all(self, relay_count: int, value: bool) -> None:
        """Scrive sequenzialmente tutti i coil (0..relay_count-1) con lock tenuto."""
        async with self._lock:
            for addr in range(relay_count):
                await self._pace()
                await self._with_retry(self._call_write_coil, addr, value)


class WaveshareCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """
    Coordinator di polling: non chiude la connessione, conta i fallimenti consecutivi.
    Le entity possono usare questa info per availability “a soglia”.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        hub: WaveshareHub,
        relay_count: int,
        input_count: int,
        scan_seconds: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="Waveshare Relay Coordinator",
            update_interval=timedelta(seconds=scan_seconds),
        )
        self.hub = hub
        self.relay_count = relay_count
        self.input_count = input_count
        self.fail_seq = 0  # fallimenti consecutivi

    async def _async_update_data(self) -> dict[str, Any]:
        # connessione viva (non chiudere in uscita)
        if not await self.hub.async_connect():
            self.fail_seq += 1
            raise UpdateFailed("Connessione Modbus fallita")

        try:
            # --- coil (relè)
            coil_resp = await self.hub.read_coils(0, self.relay_count)
            is_err = hasattr(coil_resp, "isError") and coil_resp.isError()
            if is_err:
                self.fail_seq += 1
                raise UpdateFailed(str(coil_resp))
            coils = getattr(coil_resp, "bits", [])[: self.relay_count]

            # --- ingressi discreti (se presenti)
            inputs = []
            if self.input_count:
                di_resp = await self.hub.read_discrete_inputs(0, self.input_count)
                is_err_di = hasattr(di_resp, "isError") and di_resp.isError()
                if is_err_di:
                    # alcuni device rispondono "illegal function" → ignora
                    func_code = getattr(di_resp, "function_code", None)
                    if func_code in (0x82, 130):
                        _LOGGER.debug(
                            "Discrete Inputs non supportati su %s:%s (func=%s).",
                            self.hub.host, self.hub.port, func_code
                        )
                        inputs = []
                    else:
                        self.fail_seq += 1
                        raise UpdateFailed(str(di_resp))
                else:
                    inputs = getattr(di_resp, "bits", [])[: self.input_count]

            self.fail_seq = 0
            return {"coils": coils, "inputs": inputs}

        except Exception as err:
            raise UpdateFailed(f"Errore Modbus: {err}") from err
