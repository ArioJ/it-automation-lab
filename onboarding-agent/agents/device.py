from utils import lab

from agents.base import SubAgent


class DeviceAgent(SubAgent):
    name = "device"
    allowed_tools = frozenset({"check_user_devices", "request_device_lock"})
    handlers = {
        "check_user_devices": lab.check_user_devices,
        "request_device_lock": lab.request_device_lock,
    }
