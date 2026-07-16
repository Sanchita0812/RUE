import datetime
from sqlalchemy import Column, Integer, BigInteger, String, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from rue.understanding.store.database import Base
from sqlalchemy.dialects.postgresql import ARRAY

class Repository(Base):
    __tablename__ = "repositories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False)
    url = Column(String(500), nullable=False)
    language = Column(String(50))
    indexed_at = Column(DateTime)
    index_version = Column(Integer)
    
    nodes = relationship("GraphNode", back_populates="repository")
    issues = relationship("Issue", back_populates="repository")


class GraphNode(Base):
    __tablename__ = "graph_nodes"
    
    id = Column(BigInteger, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id"))
    entity_type = Column(String(50)) # 'function', 'class', 'module'
    name = Column(String(500))
    file_path = Column(String(1000))
    line_start = Column(Integer)
    line_end = Column(Integer)
    docstring = Column(Text)
    metadata_json = Column("metadata", JSON)
    embedding = Column(Vector(384))
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    repository = relationship("Repository", back_populates="nodes")


class GraphEdge(Base):
    __tablename__ = "graph_edges"
    
    id = Column(BigInteger, primary_key=True, index=True)
    source_id = Column(BigInteger, ForeignKey("graph_nodes.id"), index=True)
    target_id = Column(BigInteger, ForeignKey("graph_nodes.id"), index=True)
    edge_type = Column(String(50), index=True) # 'calls', 'imports', 'inherits'
    weight = Column(Float, default=1.0)
    metadata_json = Column("metadata", JSON)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    source = relationship("GraphNode", foreign_keys=[source_id])
    target = relationship("GraphNode", foreign_keys=[target_id])


class Issue(Base):
    __tablename__ = "issues"
    
    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repositories.id"))
    issue_url = Column(String(500), unique=True)
    issue_text = Column(Text)
    intent_label = Column(String(50))
    entities = Column(ARRAY(String))
    analyzed_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    repository = relationship("Repository", back_populates="issues")


