import os
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import sqlite3

logger = logging.getLogger(__name__)

class TaskType(Enum):
    """Types of tasks the agent can perform"""
    MEETING_PREP = "meeting_prep"
    EMAIL_SUMMARY = "email_summary"
    CALENDAR_ANALYSIS = "calendar_analysis"
    CONTACT_RESEARCH = "contact_research"
    DOCUMENT_REVIEW = "document_review"
    FOLLOW_UP_REMINDERS = "follow_up_reminders"

class TaskStatus(Enum):
    """Status of task execution"""
    PENDING = "pending"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class Account:
    """Represents a Google account configuration"""
    account_id: str
    email: str
    credentials_file: str
    token_file: str
    display_name: str
    is_active: bool = True
    created_at: str = None
    last_used: str = None

@dataclass
class Task:
    """Represents a task to be executed by the agent"""
    task_id: str
    account_id: str
    task_type: TaskType
    title: str
    description: str
    scheduled_time: datetime
    parameters: Dict[str, Any]
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = None
    updated_at: datetime = None
    result: Dict[str, Any] = None
    error_message: str = None
    retry_count: int = 0
    max_retries: int = 3

class AccountManager:
    """Manages multiple Google accounts for the agent"""
    
    def __init__(self, accounts_db_path: str = "accounts.db"):
        self.accounts_db_path = accounts_db_path
        self.accounts: Dict[str, Account] = {}
        self._init_database()
        self._load_accounts()
    
    def _init_database(self):
        """Initialize the accounts database"""
        with sqlite3.connect(self.accounts_db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    account_id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    credentials_file TEXT NOT NULL,
                    token_file TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TEXT NOT NULL,
                    last_used TEXT
                )
            """)
            conn.commit()
    
    def account_exists(self, email: str) -> Optional[str]:
        """Check if an account with the given email exists (only active accounts)"""
        with sqlite3.connect(self.accounts_db_path) as conn:
            cursor = conn.execute("SELECT account_id FROM accounts WHERE email = ? AND is_active = TRUE", (email,))
            row = cursor.fetchone()
            return row[0] if row else None
    
    def get_inactive_account(self, email: str) -> Optional[str]:
        """Check if an inactive account with the given email exists"""
        with sqlite3.connect(self.accounts_db_path) as conn:
            cursor = conn.execute("SELECT account_id FROM accounts WHERE email = ? AND is_active = FALSE", (email,))
            row = cursor.fetchone()
            return row[0] if row else None
    
    def reactivate_account(self, account_id: str, display_name: str = None) -> bool:
        """Reactivate an inactive account"""
        try:
            with sqlite3.connect(self.accounts_db_path) as conn:
                if display_name:
                    conn.execute("""
                        UPDATE accounts 
                        SET is_active = TRUE, display_name = ?, last_used = NULL 
                        WHERE account_id = ?
                    """, (display_name, account_id))
                else:
                    conn.execute("UPDATE accounts SET is_active = TRUE WHERE account_id = ?", (account_id,))
                conn.commit()
            
            # Reload accounts from database
            self._load_accounts()
            logger.info(f"Reactivated account: {account_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to reactivate account {account_id}: {e}")
            return False
    
    def add_account(self, email: str, credentials_file: str, display_name: str) -> str:
        """Add a new account to the system"""
        # Check if active account already exists
        existing_account_id = self.account_exists(email)
        if existing_account_id:
            # Update existing account instead of creating new one
            return self.update_account(existing_account_id, display_name, credentials_file)
        
        # Check if inactive account exists
        inactive_account_id = self.get_inactive_account(email)
        if inactive_account_id:
            # Reactivate the inactive account
            self.reactivate_account(inactive_account_id, display_name)
            return inactive_account_id
        
        account_id = f"acc_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        token_file = f"tokens/token_{account_id}.json"
        
        account = Account(
            account_id=account_id,
            email=email,
            credentials_file=credentials_file,
            token_file=token_file,
            display_name=display_name,
            created_at=datetime.now().isoformat()
        )
        
        # Ensure tokens directory exists
        os.makedirs("tokens", exist_ok=True)
        
        # Save to database
        try:
            with sqlite3.connect(self.accounts_db_path) as conn:
                conn.execute("""
                    INSERT INTO accounts 
                    (account_id, email, credentials_file, token_file, display_name, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    account.account_id, account.email, account.credentials_file,
                    account.token_file, account.display_name, account.is_active,
                    account.created_at
                ))
                conn.commit()
        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                raise ValueError(f"Account with email {email} already exists. Please use a different email or update the existing account.")
            else:
                raise
        
        self.accounts[account_id] = account
        logger.info(f"Added account: {display_name} ({email})")
        return account_id
    
    def update_account(self, account_id: str, display_name: str = None, credentials_file: str = None) -> str:
        """Update an existing account"""
        with sqlite3.connect(self.accounts_db_path) as conn:
            if display_name:
                conn.execute("UPDATE accounts SET display_name = ? WHERE account_id = ?", 
                           (display_name, account_id))
            if credentials_file:
                conn.execute("UPDATE accounts SET credentials_file = ? WHERE account_id = ?", 
                           (credentials_file, account_id))
            conn.commit()
        
        # Reload account from database
        self._load_accounts()
        logger.info(f"Updated account: {account_id}")
        return account_id
    
    def _load_accounts(self):
        """Load accounts from database"""
        try:
            with sqlite3.connect(self.accounts_db_path) as conn:
                cursor = conn.execute("SELECT * FROM accounts WHERE is_active = TRUE")
                for row in cursor.fetchall():
                    account = Account(
                        account_id=row[0],
                        email=row[1],
                        credentials_file=row[2],
                        token_file=row[3],
                        display_name=row[4],
                        is_active=bool(row[5]),
                        created_at=row[6],
                        last_used=row[7]
                    )
                    self.accounts[account.account_id] = account
        except Exception as e:
            logger.error(f"Failed to load accounts: {e}")
    
    def get_account(self, account_id: str) -> Optional[Account]:
        """Get account by ID"""
        return self.accounts.get(account_id)
    
    def list_accounts(self) -> List[Account]:
        """List all active accounts"""
        return [acc for acc in self.accounts.values() if acc.is_active]
    
    def remove_account(self, account_id: str) -> bool:
        """Remove (deactivate) an account"""
        try:
            with sqlite3.connect(self.accounts_db_path) as conn:
                conn.execute("UPDATE accounts SET is_active = FALSE WHERE account_id = ?", (account_id,))
                conn.commit()
            
            # Remove from memory
            if account_id in self.accounts:
                self.accounts[account_id].is_active = False
            
            logger.info(f"Removed account: {account_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to remove account {account_id}: {e}")
            return False
    
    def get_account_by_email(self, email: str) -> Optional[Account]:
        """Get account by email"""
        for account in self.accounts.values():
            if account.email == email and account.is_active:
                return account
        return None
    
    def update_last_used(self, account_id: str):
        """Update the last used timestamp for an account"""
        if account_id in self.accounts:
            self.accounts[account_id].last_used = datetime.now().isoformat()
            with sqlite3.connect(self.accounts_db_path) as conn:
                conn.execute(
                    "UPDATE accounts SET last_used = ? WHERE account_id = ?",
                    (self.accounts[account_id].last_used, account_id)
                )
                conn.commit()

class TaskManager:
    """Manages task scheduling and execution"""
    
    def __init__(self, tasks_db_path: str = "tasks.db"):
        self.tasks_db_path = tasks_db_path
        self.tasks: Dict[str, Task] = {}
        self._init_database()
        self._load_tasks()
    
    def _init_database(self):
        """Initialize the tasks database"""
        with sqlite3.connect(self.tasks_db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    account_id TEXT NOT NULL,
                    task_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    scheduled_time TEXT NOT NULL,
                    parameters TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    result TEXT,
                    error_message TEXT,
                    retry_count INTEGER DEFAULT 0,
                    max_retries INTEGER DEFAULT 3
                )
            """)
            conn.commit()
    
    def create_task(self, account_id: str, task_type: TaskType, title: str, 
                   description: str, scheduled_time: datetime, 
                   parameters: Dict[str, Any] = None) -> str:
        """Create a new task"""
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        task = Task(
            task_id=task_id,
            account_id=account_id,
            task_type=task_type,
            title=title,
            description=description,
            scheduled_time=scheduled_time,
            parameters=parameters or {},
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Save to database
        with sqlite3.connect(self.tasks_db_path) as conn:
            conn.execute("""
                INSERT INTO tasks 
                (task_id, account_id, task_type, title, description, scheduled_time, 
                 parameters, status, created_at, updated_at, retry_count, max_retries)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                task.task_id, task.account_id, task.task_type.value,
                task.title, task.description, task.scheduled_time.isoformat(),
                json.dumps(task.parameters), task.status.value,
                task.created_at.isoformat(), task.updated_at.isoformat(),
                task.retry_count, task.max_retries
            ))
            conn.commit()
        
        self.tasks[task_id] = task
        logger.info(f"Created task: {title} (ID: {task_id})")
        return task_id
    
    def _load_tasks(self):
        """Load tasks from database"""
        try:
            with sqlite3.connect(self.tasks_db_path) as conn:
                cursor = conn.execute("""
                    SELECT * FROM tasks 
                    WHERE status IN ('pending', 'scheduled', 'in_progress')
                    ORDER BY scheduled_time
                """)
                for row in cursor.fetchall():
                    task = Task(
                        task_id=row[0],
                        account_id=row[1],
                        task_type=TaskType(row[2]),
                        title=row[3],
                        description=row[4],
                        scheduled_time=datetime.fromisoformat(row[5]),
                        parameters=json.loads(row[6]),
                        status=TaskStatus(row[7]),
                        created_at=datetime.fromisoformat(row[8]),
                        updated_at=datetime.fromisoformat(row[9]),
                        result=json.loads(row[10]) if row[10] else None,
                        error_message=row[11],
                        retry_count=row[12],
                        max_retries=row[13]
                    )
                    self.tasks[task.task_id] = task
        except Exception as e:
            logger.error(f"Failed to load tasks: {e}")
    
    def get_pending_tasks(self, account_id: str = None) -> List[Task]:
        """Get pending tasks, optionally filtered by account"""
        now = datetime.now()
        pending_tasks = []
        
        for task in self.tasks.values():
            if task.status == TaskStatus.PENDING and task.scheduled_time <= now:
                if account_id is None or task.account_id == account_id:
                    pending_tasks.append(task)
        
        return sorted(pending_tasks, key=lambda t: t.scheduled_time)
    
    def update_task_status(self, task_id: str, status: TaskStatus, 
                          result: Dict[str, Any] = None, error_message: str = None):
        """Update task status and result"""
        if task_id in self.tasks:
            task = self.tasks[task_id]
            task.status = status
            task.updated_at = datetime.now()
            
            if result:
                task.result = result
            if error_message:
                task.error_message = error_message
            
            # Update database
            with sqlite3.connect(self.tasks_db_path) as conn:
                conn.execute("""
                    UPDATE tasks 
                    SET status = ?, updated_at = ?, result = ?, error_message = ?
                    WHERE task_id = ?
                """, (
                    status.value, task.updated_at.isoformat(),
                    json.dumps(result) if result else None,
                    error_message, task_id
                ))
                conn.commit()
    
    def get_task_history(self, account_id: str = None, limit: int = 50) -> List[Task]:
        """Get task execution history"""
        query = "SELECT * FROM tasks WHERE 1=1"
        params = []
        
        if account_id:
            query += " AND account_id = ?"
            params.append(account_id)
        
        query += " ORDER BY updated_at DESC LIMIT ?"
        params.append(limit)
        
        tasks = []
        with sqlite3.connect(self.tasks_db_path) as conn:
            cursor = conn.execute(query, params)
            for row in cursor.fetchall():
                task = Task(
                    task_id=row[0],
                    account_id=row[1],
                    task_type=TaskType(row[2]),
                    title=row[3],
                    description=row[4],
                    scheduled_time=datetime.fromisoformat(row[5]),
                    parameters=json.loads(row[6]),
                    status=TaskStatus(row[7]),
                    created_at=datetime.fromisoformat(row[8]),
                    updated_at=datetime.fromisoformat(row[9]),
                    result=json.loads(row[10]) if row[10] else None,
                    error_message=row[11],
                    retry_count=row[12],
                    max_retries=row[13]
                )
                tasks.append(task)
        
        return tasks
