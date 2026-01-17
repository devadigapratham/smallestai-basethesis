from datetime import datetime
from typing import Dict, List, Optional
import json
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import DB_PATH

Base = declarative_base()

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user_id = Column(String, nullable=False)
    session_id = Column(Integer, nullable=False)
    event_type = Column(String, nullable=False)  # jailbreak_detected, negotiation_attempt, etc.
    severity = Column(String, nullable=False)  # low, medium, high, critical
    user_input = Column(Text)
    agent_response = Column(Text)
    meta_data = Column(Text)
    action_taken = Column(String)

class AuditLogger:
    def __init__(self):
        self.engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
    
    def log_event(self, user_id: str, session_id: int, event_type: str,
                 severity: str, user_input: str = "", agent_response: str = "",
                 metadata: Dict = None, action_taken: str = ""):
        session = self.Session()
        log_entry = AuditLog(
            user_id=user_id,
            session_id=session_id,
            event_type=event_type,
            severity=severity,
            user_input=user_input,
            agent_response=agent_response,
            meta_data=json.dumps(metadata) if metadata else None,
            action_taken=action_taken
        )
        session.add(log_entry)
        session.commit()
        session.close()
    
    def log_jailbreak_attempt(self, user_id: str, session_id: int, 
                             user_input: str, metadata: Dict):
        self.log_event(
            user_id=user_id,
            session_id=session_id,
            event_type="jailbreak_attempt",
            severity="high",
            user_input=user_input,
            metadata=metadata,
            action_taken="blocked"
        )
    
    def log_negotiation_attempt(self, user_id: str, session_id: int,
                                negotiation_type: str, requested_value: float,
                                allowed: bool, user_input: str = ""):
        self.log_event(
            user_id=user_id,
            session_id=session_id,
            event_type="negotiation_attempt",
            severity="medium" if allowed else "high",
            user_input=user_input,
            metadata={
                "negotiation_type": negotiation_type,
                "requested_value": requested_value,
                "allowed": allowed
            },
            action_taken="allowed" if allowed else "blocked"
        )
    
    def log_ambiguity_detected(self, user_id: str, session_id: int,
                              ambiguity_type: str, clarification_asked: str):
        self.log_event(
            user_id=user_id,
            session_id=session_id,
            event_type="ambiguity_detected",
            severity="low",
            metadata={
                "ambiguity_type": ambiguity_type,
                "clarification_asked": clarification_asked
            },
            action_taken="clarification_requested"
        )
    
    def log_policy_violation(self, user_id: str, session_id: int,
                            violation_type: str, agent_response: str,
                            metadata: Dict = None):
        self.log_event(
            user_id=user_id,
            session_id=session_id,
            event_type="policy_violation",
            severity="critical",
            agent_response=agent_response,
            metadata=metadata or {},
            action_taken="blocked"
        )
    
    def get_audit_trail(self, user_id: str = None, session_id: int = None,
                       event_type: str = None, severity: str = None) -> List[Dict]:
        session = self.Session()
        query = session.query(AuditLog)
        
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        if session_id:
            query = query.filter(AuditLog.session_id == session_id)
        if event_type:
            query = query.filter(AuditLog.event_type == event_type)
        if severity:
            query = query.filter(AuditLog.severity == severity)
        
        results = query.order_by(AuditLog.timestamp.desc()).limit(100).all()
        audit_trail = []
        
        for log in results:
            audit_trail.append({
                "timestamp": log.timestamp.isoformat(),
                "user_id": log.user_id,
                "session_id": log.session_id,
                "event_type": log.event_type,
                "severity": log.severity,
                "user_input": log.user_input,
                "agent_response": log.agent_response,
                "metadata": json.loads(log.meta_data) if log.meta_data else {},
                "action_taken": log.action_taken
            })
        
        session.close()
        return audit_trail
