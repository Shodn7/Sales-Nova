import random
from datetime import datetime, date, timedelta
from app.db.database import SessionLocal, init_db
from app.db.models import Company, Contact, Lead, Deal, Activity, Task, StageHistory
 
# --- Config ---
NUM_COMPANIES  = 5_000
NUM_CONTACTS   = 20_000
NUM_LEADS      = 50_000
NUM_DEALS      = 50_000
NUM_ACTIVITIES = 60_000
NUM_TASKS      = 30_000
 
BATCH_SIZE = 500
 
# --- Static English Data Pools ---
FIRST_NAMES = [
    "James", "John", "Robert", "Michael", "William", "David", "Richard",
    "Joseph", "Thomas", "Charles", "Emily", "Emma", "Olivia", "Sophia",
    "Isabella", "Mia", "Charlotte", "Amelia", "Harper", "Evelyn",
    "Liam", "Noah", "Oliver", "Elijah", "Lucas", "Mason", "Logan",
    "Ethan", "Aiden", "Jackson", "Sarah", "Jessica", "Ashley", "Amanda",
    "Daniel", "Matthew", "Anthony", "Mark", "Donald", "Steven", "Paul",
    "Andrew", "Joshua", "Kenneth", "Kevin", "Brian", "George", "Timothy",
]
 
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Wilson", "Anderson", "Taylor", "Thomas", "Jackson", "White",
    "Harris", "Martin", "Thompson", "Young", "Allen", "King", "Wright",
    "Scott", "Green", "Baker", "Adams", "Nelson", "Carter", "Mitchell",
    "Perez", "Roberts", "Turner", "Phillips", "Campbell", "Parker", "Evans",
    "Edwards", "Collins", "Stewart", "Morris", "Rogers", "Reed", "Cook",
]
 
CITIES = [
    "Riyadh", "Jeddah", "Dammam", "Khobar", "Mecca", "Medina", "Tabuk",
    "Dubai", "Abu Dhabi", "Sharjah", "Ajman",
    "Kuwait City", "Salmiya", "Hawalli",
    "Manama", "Riffa",
    "Muscat", "Salalah",
    "Doha", "Al Rayyan",
    "Amman", "Irbid",
    "Cairo", "Alexandria", "Giza",
    "Toronto", "Vancouver", "Montreal",
    "London", "Manchester", "Birmingham",
]
 
INDUSTRIES = [
    "Technology", "Healthcare", "Education", "Finance", "Real Estate",
    "Retail", "Manufacturing", "Logistics", "Consulting", "Energy",
    "Telecommunications", "Media", "Construction", "Government", "NGO",
]
 
COMPANY_SUFFIXES = [
    "Tech", "Solutions", "Group", "Corp", "Holding",
    "Systems", "Services", "Ventures", "Digital", "Global",
    "International", "Partners", "Co", "Labs", "Innovations",
]
 
LEAD_STATUSES  = ["new", "qualified", "proposal", "negotiation", "won", "lost"]
LEAD_SOURCES   = ["call", "email", "referral", "website", "event", "social_media", "cold_outreach"]
DEAL_STAGES = ["open"] * 50 + ["won"] * 30 + ["lost"] * 20
ACTIVITY_TYPES = ["call", "email", "meeting", "note"]
TASK_STATUSES  = ["open", "done"]
 
NOTES_POOL = [
    "Discussed AI bootcamp for 20 employees",
    "Client requested proposal by end of week",
    "Budget approved at 50K USD",
    "Follow-up scheduled for next Monday",
    "Interested in digital transformation package",
    "Decision maker is on vacation, call back in 2 weeks",
    "Sent proposal, waiting for feedback",
    "Meeting went well, moving to negotiation",
    "Client comparing with competitor",
    "Closed deal successfully",
    "Client lost interest after pricing discussion",
    "Referral from GulfTech account",
    "Demo scheduled for Thursday",
    "Technical requirements sent",
    "Contract under legal review",
    "Initial discovery call completed",
    "Needs executive approval before moving forward",
    "Requested case studies from similar industries",
    "Interested in a pilot program first",
    "Budget cycle starts next quarter",
]
 
TASK_TITLES = [
    "Send proposal",
    "Follow up call",
    "Schedule demo",
    "Send contract",
    "Check budget approval",
    "Confirm meeting time",
    "Send case studies",
    "Follow up on proposal feedback",
    "Prepare pricing breakdown",
    "Connect with decision maker",
    "Send onboarding materials",
    "Schedule kickoff meeting",
    "Prepare executive summary",
    "Send NDA for signature",
    "Verify technical requirements",
]
 
OWNERS = [
    "James Carter", "Emily Davis", "Michael Brown", "Sarah Wilson",
    "David Johnson", "Jessica Taylor", "Robert Anderson", "Ashley Thomas",
    "Christopher Martin", "Amanda White",
]
 
EMAIL_DOMAINS = [
    "gmail.com", "outlook.com", "yahoo.com", "company.com",
    "business.net", "corp.io", "enterprise.co",
]
 
 
# --- Helpers ---
def random_name():
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
 
def random_email(name):
    clean = name.lower().replace(" ", ".")
    return f"{clean}{random.randint(1, 999)}@{random.choice(EMAIL_DOMAINS)}"
 
def random_phone():
    return f"+1-{random.randint(200,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}"
 
def random_company_name():
    word = random.choice(LAST_NAMES) if random.random() > 0.5 else random.choice(CITIES)
    suffix = random.choice(COMPANY_SUFFIXES)
    return f"{word} {suffix}"
 
def random_date(start_days=30, end_days=90):
    delta = random.randint(start_days, end_days)
    return date.today() + timedelta(days=delta)
 
def random_datetime(start_days_ago=365):
    delta = random.randint(0, start_days_ago)
    return datetime.now() - timedelta(days=delta, hours=random.randint(0, 23))
 
 
# --- Main Generator ---
def generate():
    init_db()
    db = SessionLocal()
 
    # Companies
    print("Generating companies...")
    batch = []
    for _ in range(NUM_COMPANIES):
        batch.append(Company(
            name=random_company_name(),
            industry=random.choice(INDUSTRIES),
            created_at=random_datetime(730),
        ))
        if len(batch) >= BATCH_SIZE:
            db.bulk_save_objects(batch)
            db.commit()
            batch = []
    if batch:
        db.bulk_save_objects(batch)
        db.commit()
    company_ids = [r.id for r in db.query(Company.id).all()]
    print(f"   {len(company_ids)} companies created")
 
    # Contacts
    print("Generating contacts...")
    batch = []
    for _ in range(NUM_CONTACTS):
        name = random_name()
        batch.append(Contact(
            name=name,
            email=random_email(name),
            phone=random_phone(),
            company_id=random.choice(company_ids),
        ))
        if len(batch) >= BATCH_SIZE:
            db.bulk_save_objects(batch)
            db.commit()
            batch = []
    if batch:
        db.bulk_save_objects(batch)
        db.commit()
    contact_ids = [r.id for r in db.query(Contact.id).all()]
    print(f"   {len(contact_ids)} contacts created")
 
    # Leads + Stage History
    print("Generating leads + stage history...")
    batch_leads = []
    batch_stages = []
    for _ in range(NUM_LEADS):
        batch_leads.append(Lead(
            company_id=random.choice(company_ids),
            contact_id=random.choice(contact_ids),
            status=random.choice(LEAD_STATUSES),
            source=random.choice(LEAD_SOURCES),
            owner=random.choice(OWNERS),
            created_at=random_datetime(365),
        ))
        if len(batch_leads) >= BATCH_SIZE:
            db.bulk_save_objects(batch_leads)
            db.commit()
            batch_leads = []
    if batch_leads:
        db.bulk_save_objects(batch_leads)
        db.commit()
    lead_ids = [r.id for r in db.query(Lead.id).all()]
 
    stages_order = ["new", "qualified", "proposal", "negotiation", "won"]
    for lead_id in random.sample(lead_ids, min(len(lead_ids), 40_000)):
        transitions = random.randint(1, 3)
        for t in range(transitions):
            from_s = stages_order[t] if t < len(stages_order) - 1 else "negotiation"
            to_s   = stages_order[t+1] if t+1 < len(stages_order) else "won"
            batch_stages.append(StageHistory(
                lead_id=lead_id,
                from_stage=from_s,
                to_stage=to_s,
                changed_at=random_datetime(300),
            ))
        if len(batch_stages) >= BATCH_SIZE:
            db.bulk_save_objects(batch_stages)
            db.commit()
            batch_stages = []
    if batch_stages:
        db.bulk_save_objects(batch_stages)
        db.commit()
    print(f"   {len(lead_ids)} leads + stage history created")
 
    # Deals
    print("Generating deals...")
    batch = []
    for _ in range(NUM_DEALS):
        batch.append(Deal(
            lead_id=random.choice(lead_ids),
            value=round(random.uniform(10_000, 500_000), 2),
            stage=random.choice(DEAL_STAGES),
            probability=round(random.uniform(0.1, 1.0), 2),
            expected_close_date=random_date(30, 180),
        ))
        if len(batch) >= BATCH_SIZE:
            db.bulk_save_objects(batch)
            db.commit()
            batch = []
    if batch:
        db.bulk_save_objects(batch)
        db.commit()
    print(f"   {NUM_DEALS} deals created")
 
    # Activities
    print("Generating activities...")
    batch = []
    for _ in range(NUM_ACTIVITIES):
        batch.append(Activity(
            lead_id=random.choice(lead_ids),
            activity_type=random.choice(ACTIVITY_TYPES),
            note=random.choice(NOTES_POOL),
            created_at=random_datetime(365),
        ))
        if len(batch) >= BATCH_SIZE:
            db.bulk_save_objects(batch)
            db.commit()
            batch = []
    if batch:
        db.bulk_save_objects(batch)
        db.commit()
    print(f"   {NUM_ACTIVITIES} activities created")
 
    # Tasks
    print("Generating tasks...")
    batch = []
    for _ in range(NUM_TASKS):
        batch.append(Task(
            lead_id=random.choice(lead_ids),
            title=random.choice(TASK_TITLES),
            due_date=random_date(30, 90),
            status=random.choice(TASK_STATUSES),
        ))
        if len(batch) >= BATCH_SIZE:
            db.bulk_save_objects(batch)
            db.commit()
            batch = []
    if batch:
        db.bulk_save_objects(batch)
        db.commit()
    print(f"   {NUM_TASKS} tasks created")
 
    db.close()
    total = NUM_COMPANIES + NUM_CONTACTS + NUM_LEADS + NUM_DEALS + NUM_ACTIVITIES + NUM_TASKS
    print(f"\nDone! Total records generated: {total:,}")
 
 
if __name__ == "__main__":
    generate()