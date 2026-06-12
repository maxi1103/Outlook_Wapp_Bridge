from datetime import datetime, timedelta, timezone
from typing import Dict, List

from sqlalchemy import func

from src.database.connection import db_manager
from src.database.models import Email, Message, Ticket
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class ReportService:
    def generate_daily_summary(self) -> Dict:
        session = db_manager.get_session()
        try:
            today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

            emails_received = (
                session.query(func.count(Email.id))
                .filter(Email.created_at >= today_start)
                .scalar() or 0
            )

            replies_sent = (
                session.query(func.count(Message.id))
                .filter(
                    Message.direction == "incoming",
                    Message.source == "whatsapp",
                    Message.sent_at >= today_start,
                )
                .scalar() or 0
            )

            active_tickets = (
                session.query(func.count(Ticket.id))
                .filter(Ticket.status.in_(["open", "replied"]))
                .scalar() or 0
            )

            closed_tickets = (
                session.query(func.count(Ticket.id))
                .filter(
                    Ticket.status == "closed",
                    Ticket.closed_at >= today_start,
                )
                .scalar() or 0
            )

            return {
                "date": today_start.date().isoformat(),
                "emails_received": emails_received,
                "replies_sent": replies_sent,
                "active_tickets": active_tickets,
                "closed_tickets_today": closed_tickets,
            }

        finally:
            session.close()

    def generate_weekly_report(self) -> Dict:
        session = db_manager.get_session()
        try:
            week_ago = datetime.now(timezone.utc) - timedelta(days=7)

            daily_stats = (
                session.query(
                    func.date(Email.created_at).label("date"),
                    func.count(Email.id).label("count"),
                )
                .filter(Email.created_at >= week_ago)
                .group_by(func.date(Email.created_at))
                .all()
            )

            return {
                "period": f"{week_ago.date()} to {datetime.now(timezone.utc).date()}",
                "total_emails": sum(r.count for r in daily_stats),
                "by_day": {str(r.date): r.count for r in daily_stats},
                "total_active_tickets": (
                    session.query(func.count(Ticket.id))
                    .filter(Ticket.status.in_(["open", "replied"]))
                    .scalar() or 0
                ),
            }

        finally:
            session.close()

    def get_ticket_summary(self, status: str = None) -> List[Dict]:
        session = db_manager.get_session()
        try:
            query = session.query(
                Ticket.code,
                Ticket.status,
                Ticket.created_at,
                Email.subject,
                Email.sender_email,
            ).outerjoin(Email, Ticket.email_id == Email.id)

            if status:
                query = query.filter(Ticket.status == status)

            query = query.order_by(Ticket.created_at.desc()).limit(50)

            results = []
            for row in query.all():
                results.append({
                    "ticket": row.code,
                    "status": row.status,
                    "created": row.created_at.isoformat() if row.created_at else None,
                    "subject": row.subject,
                    "from": row.sender_email,
                })

            return results

        finally:
            session.close()

    def log_report(self, report: Dict, report_type: str = "daily"):
        log.info(f"Report [{report_type}]: {report}")
