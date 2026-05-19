import logging
from notifications import check_and_send_vaccine_reminders

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def start_scheduler():
    logger.info("⏳ Running reminder check ONCE at backend startup...")
    count = check_and_send_vaccine_reminders()
    logger.info(f"📩 Total SMS sent at startup: {count}")
