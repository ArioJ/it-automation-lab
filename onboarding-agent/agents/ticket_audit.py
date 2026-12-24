from utils import lab

from agents.base import SubAgent


class TicketAuditAgent(SubAgent):
    name = "ticket_audit"
    allowed_tools = frozenset({"create_jira_ticket", "link_runbook", "log_audit"})
    handlers = {
        "create_jira_ticket": lab.create_jira_ticket,
        "link_runbook": lab.link_runbook,
        "log_audit": lab.log_audit,
    }
