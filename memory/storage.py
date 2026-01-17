from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json
from typing import Dict, List, Optional
from config import DB_PATH

Base = declarative_base()


# SQLAlchemy Model for Sessions
class Session(Base):
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String, nullable=False)
    session_number = Column(Integer, nullable=False)
    date = Column(String, nullable=False)  # "Monday", "Wednesday", "Friday"
    created_at = Column(DateTime, default=datetime.utcnow)


# SQLAlchemy Model for Facts
class Fact(Base):
    __tablename__ = "facts"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, nullable=False)
    fact_type = Column(String, nullable=False)  # location, work_status, spending_pattern, etc.
    value = Column(Text, nullable=False)  # JSON string for complex values
    extracted_at = Column(DateTime, default=datetime.utcnow)
    confidence = Column(Float, default=1.0)

# SQLAlchemy Model for Implications
class Implication(Base):
    __tablename__ = "implications"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, nullable=False)
    implication_type = Column(String, nullable=False)
    calculated_value = Column(Float, nullable=False)
    meta_data = Column(Text)
    calculated_at = Column(DateTime, default=datetime.utcnow)
    confidence = Column(Float, default=1.0)

# SQLAlchemy Model for Callback (handles user interruptions)
class Callback(Base):
    __tablename__ = "callbacks"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String, nullable=False)
    session_id = Column(Integer, nullable=False)
    session_number = Column(Integer, nullable=False)
    requested_at = Column(DateTime, default=datetime.utcnow)
    preferred_time = Column(String)  # "later today", "tomorrow", "next week", etc.
    reason = Column(Text)  # User's reason for callback
    conversation_state = Column(Text)  # JSON string of conversation history
    status = Column(String, default="pending")  # pending, completed, cancelled
    completed_at = Column(DateTime, nullable=True)


class MemoryStorage:
    def __init__(self):
        self.engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
    
    def create_session(self, user_id: str, session_number: int, date: str) -> int:
        session = self.Session()
        new_session = Session(
            user_id=user_id,
            session_number=session_number,
            date=date
        )
        session.add(new_session)
        session.commit()
        session_id = new_session.id
        session.close()
        return session_id
    
    def store_fact(self, session_id: int, fact_type: str, value: any, confidence: float = 1.0):
        session = self.Session()
        fact = Fact(
            session_id=session_id,
            fact_type=fact_type,
            value=json.dumps(value) if not isinstance(value, str) else value,
            confidence=confidence
        )
        session.add(fact)
        session.commit()
        session.close()
    
    def store_implication(self, session_id: int, implication_type: str, 
                          calculated_value, metadata: Dict = None, confidence: float = 1.0):
        session = self.Session()
        
        # Handle string values (like "value_proposition") - store in metadata, use 0.0 for calculated_value
        if isinstance(calculated_value, str):
            if metadata is None:
                metadata = {}
            metadata["value"] = calculated_value
            calculated_value = 0.0
        elif calculated_value is None:
            calculated_value = 0.0
        
        # Ensure calculated_value is a float
        try:
            calculated_value = float(calculated_value)
        except (ValueError, TypeError):
            if metadata is None:
                metadata = {}
            metadata["value"] = str(calculated_value)
            calculated_value = 0.0
        
        implication = Implication(
            session_id=session_id,
            implication_type=implication_type,
            calculated_value=calculated_value,
            meta_data=json.dumps(metadata) if metadata else None,
            confidence=confidence
        )
        session.add(implication)
        session.commit()
        session.close()
    
    def get_facts(self, user_id: str, fact_type: Optional[str] = None) -> List[Dict]:
        session = self.Session()
        query = session.query(Fact, Session).join(Session, Fact.session_id == Session.id).filter(Session.user_id == user_id)
        
        if fact_type:
            query = query.filter(Fact.fact_type == fact_type)
        
        results = query.order_by(Fact.extracted_at.desc()).all()
        facts = []
        for fact, sess in results:
            try:
                value = json.loads(fact.value)
            except:
                value = fact.value
            facts.append({
                "fact_type": fact.fact_type,
                "value": value,
                "session_number": sess.session_number,
                "confidence": fact.confidence
            })
        session.close()
        return facts
    
    def get_implications(self, user_id: str, implication_type: Optional[str] = None) -> List[Dict]:
        session = self.Session()
        query = session.query(Implication, Session).join(Session, Implication.session_id == Session.id).filter(Session.user_id == user_id)
        
        if implication_type:
            query = query.filter(Implication.implication_type == implication_type)
        
        results = query.order_by(Implication.calculated_at.desc()).all()
        implications = []
        for impl, sess in results:
            meta_data = json.loads(impl.meta_data) if impl.meta_data else {}
            # If value was stored as string in metadata, use that instead of calculated_value
            calculated_value = meta_data.get("value") if meta_data.get("value") else impl.calculated_value
            implications.append({
                "implication_type": impl.implication_type,
                "calculated_value": calculated_value,
                "metadata": meta_data,
                "session_number": sess.session_number,
                "confidence": impl.confidence
            })
        session.close()
        return implications
    
    def get_user_sessions(self, user_id: str) -> List[Dict]:
        session = self.Session()
        sessions = session.query(Session).filter(Session.user_id == user_id).order_by(Session.session_number).all()
        result = [{"id": s.id, "session_number": s.session_number, "date": s.date} for s in sessions]
        session.close()
        return result
    
    def create_callback(self, user_id: str, session_id: int, session_number: int, 
                       preferred_time: str = None, reason: str = None, 
                       conversation_state: str = None) -> int:
        session = self.Session()
        callback = Callback(
            user_id=user_id,
            session_id=session_id,
            session_number=session_number,
            preferred_time=preferred_time,
            reason=reason,
            conversation_state=conversation_state,
            status="pending"
        )
        session.add(callback)
        session.commit()
        callback_id = callback.id
        session.close()
        return callback_id
    
    def get_pending_callbacks(self, user_id: str = None) -> List[Dict]:
        session = self.Session()
        query = session.query(Callback).filter(Callback.status == "pending")
        if user_id:
            query = query.filter(Callback.user_id == user_id)
        callbacks = query.order_by(Callback.requested_at).all()
        result = [{
            "id": c.id,
            "user_id": c.user_id,
            "session_id": c.session_id,
            "session_number": c.session_number,
            "preferred_time": c.preferred_time,
            "reason": c.reason,
            "requested_at": c.requested_at.isoformat() if c.requested_at else None,
            "conversation_state": json.loads(c.conversation_state) if c.conversation_state else None
        } for c in callbacks]
        session.close()
        return result
    
    def mark_callback_completed(self, callback_id: int):
        session = self.Session()
        callback = session.query(Callback).filter(Callback.id == callback_id).first()
        if callback:
            callback.status = "completed"
            callback.completed_at = datetime.utcnow()
            session.commit()
        session.close()