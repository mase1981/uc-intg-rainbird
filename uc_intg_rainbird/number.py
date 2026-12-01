"""Rain Bird rain-delay number (0-14 days, Remote firmware 2.14.0+)."""

import logging
from typing import Any

from ucapi import StatusCodes, number
from ucapi_framework import NumberEntity

from uc_intg_rainbird.config import RainbirdConfig
from uc_intg_rainbird.const import RAIN_DELAY_MAX, RAIN_DELAY_MIN, STATE_ON
from uc_intg_rainbird.device import RainbirdDevice

_LOG = logging.getLogger(__name__)


class RainDelayNumber(NumberEntity):
    """Sets and displays the current rain delay in days."""

    def __init__(self, device_config: RainbirdConfig, device: RainbirdDevice) -> None:
        self._device = device
        super().__init__(
            f"number.{device_config.identifier}.rain_delay",
            f"{device_config.name} Rain Delay Days",
            [],
            {number.Attributes.STATE: number.States.UNKNOWN, number.Attributes.VALUE: None},
            options={
                number.Options.MIN: RAIN_DELAY_MIN,
                number.Options.MAX: RAIN_DELAY_MAX,
                number.Options.STEP: 1,
                number.Options.DECIMALS: 0,
                number.Options.UNIT: "days",
                number.Options.DISPLAY_MODE: number.DisplayMode.SLIDER,
            },
            cmd_handler=self._handle_command,
        )
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        if self._device.state != STATE_ON:
            self.update({number.Attributes.STATE: number.States.UNAVAILABLE})
            return
        self.update({number.Attributes.STATE: number.States.ON, number.Attributes.VALUE: self._device.rain_delay})

    async def _handle_command(self, entity: Any, cmd_id: str, params: dict | None = None, *_a: Any) -> StatusCodes:
        params = params or {}
        step = params.get("step") or 1
        try:
            if cmd_id == number.Commands.SET_VALUE and "value" in params:
                target = float(params["value"])
            elif cmd_id == number.Commands.INCREMENT:
                target = self._device.rain_delay + step
            elif cmd_id == number.Commands.DECREMENT:
                target = self._device.rain_delay - step
            else:
                return StatusCodes.NOT_IMPLEMENTED
            days = max(RAIN_DELAY_MIN, min(RAIN_DELAY_MAX, round(target)))
            if await self._device.set_rain_delay(days):
                return StatusCodes.OK
            return StatusCodes.SERVER_ERROR
        except (TypeError, ValueError):
            return StatusCodes.BAD_REQUEST
        except Exception as err:  # pylint: disable=broad-exception-caught
            _LOG.error("[%s] Rain-delay number error (%s): %s", entity.id, cmd_id, err)
            return StatusCodes.SERVER_ERROR


def create_number(device_config: RainbirdConfig, device: RainbirdDevice) -> list[NumberEntity]:
    return [RainDelayNumber(device_config, device)]
