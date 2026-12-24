from utils import lab

from agents.base import SubAgent


class IdentityAgent(SubAgent):
    name = "identity"
    allowed_tools = frozenset({"create_user", "request_disable_user"})
    handlers = {
        "create_user": lab.create_user,
        "request_disable_user": lab.request_disable_user,
    }
