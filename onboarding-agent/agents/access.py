from utils import lab

from agents.base import SubAgent


class AccessAgent(SubAgent):
    name = "access"
    allowed_tools = frozenset({"assign_group", "assign_licence"})
    handlers = {
        "assign_group": lab.assign_group,
        "assign_licence": lab.assign_licence,
    }
