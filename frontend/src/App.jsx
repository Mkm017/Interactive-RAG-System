import React, { useState, useEffect, useRef } from "react";
import { 
  MessageSquare, 
  UploadCloud, 
  Trash2, 
  Database, 
  Send, 
  FileText, 
  AlertTriangle,
  RefreshCw,
  Sparkles,
  Bot,
  User,
  Copy,
  Check,
  RotateCcw,
  Menu,
  X
} from "lucide-react";

// API Base URL (dynamically resolves to port 8000 on the host machine)
const API_URL = `http://${window.location.hostname}:8000`;

// Custom markdown & citation renderer
const renderResponseText = (text) => {
  if (!text) return "";
  
  // Secure HTML escape
  let html = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
  
  // 1. Headers: ### Title -> <h3>Title</h3>
  html = html.replace(/^### (.*?)$/gm, "<h3>$1</h3>");
  
  // 2. Bold: **text** -> <strong>text</strong>
  html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  
  // 3. Lists: - item or * item -> <li>item</li>
  html = html.replace(/^[*-] (.*?)$/gm, "<li>$1</li>");
  
  // 4. Citation References: [Source: file.txt] -> citation pill
  html = html.replace(/\[Source:\s*([^\]]+)\]/g, (match, p1) => {
    const files = p1.split(",").map(f => f.trim());
    return files.map(f => `<span class="citation-reference">${f}</span>`).join(" ");
  });

  // Group paragraphs & lists
  const blocks = html.split("\n\n");
  const processed = blocks.map(block => {
    const trimmed = block.trim();
    if (trimmed.startsWith("<h3>") || trimmed.startsWith("<li>")) {
      return block;
    }
    if (trimmed.includes("<li>")) {
      return `<ul>${block}</ul>`;
    }
    return `<p>${block}</p>`;
  });
  
  return processed.join("");
};

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [activeDoc, setActiveDoc] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState("");
  const [stats, setStats] = useState({ points_count: 0, vectors_count: 0 });
  const [uploading, setUploading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState(null);
  const [expandedCitations, setExpandedCitations] = useState({});
  const [activeDebugTab, setActiveDebugTab] = useState({});
  const [showDebugPanel, setShowDebugPanel] = useState({});
  const [isDragging, setIsDragging] = useState(false);
  const [copiedIndex, setCopiedIndex] = useState(null);
  const [showSidebarMobile, setShowSidebarMobile] = useState(false);
  
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  // Fetch documents list and stats
  const refreshData = async () => {
    try {
      const docsRes = await fetch(`${API_URL}/ingest/documents`);
      if (docsRes.ok) {
        const docsData = await docsRes.json();
        setDocuments(docsData);
      }
      
      const statsRes = await fetch(`${API_URL}/stats`);
      if (statsRes.ok) {
        const statsData = await statsRes.json();
        setStats(statsData);
      }
    } catch (err) {
      console.error("Failed to fetch data:", err);
    }
  };

  useEffect(() => {
    refreshData();
  }, []);

  // Auto-scroll chat to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Global window Drag and Drop event handling
  useEffect(() => {
    const handleDragOver = (e) => {
      e.preventDefault();
      e.stopPropagation();
    };

    const handleDragEnter = (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (e.dataTransfer.items && e.dataTransfer.items.length > 0) {
        setIsDragging(true);
      }
    };

    const handleDragLeave = (e) => {
      e.preventDefault();
      e.stopPropagation();
      // Only set to false if we leave the window container
      if (e.clientX === 0 && e.clientY === 0) {
        setIsDragging(false);
      }
    };

    const handleDrop = async (e) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);
      
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        const file = e.dataTransfer.files[0];
        const lowerName = file.name.toLowerCase();
        if (lowerName.endsWith(".pdf") || lowerName.endsWith(".txt") || lowerName.endsWith(".docx") || lowerName.endsWith(".xlsx") || lowerName.endsWith(".xls")) {
          await uploadFile(file);
        } else {
          setError("Unsupported file format. Please drop PDF, TXT, DOCX, or XLSX files.");
        }
      }
    };

    window.addEventListener("dragenter", handleDragEnter);
    window.addEventListener("dragover", handleDragOver);
    window.addEventListener("dragleave", handleDragLeave);
    window.addEventListener("drop", handleDrop);

    return () => {
      window.removeEventListener("dragenter", handleDragEnter);
      window.removeEventListener("dragover", handleDragOver);
      window.removeEventListener("dragleave", handleDragLeave);
      window.removeEventListener("drop", handleDrop);
    };
  }, []);

  // Shared file upload function
  const uploadFile = async (file) => {
    setUploading(true);
    setError(null);
    
    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_URL}/ingest/file`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error("Failed to ingest document.");
      }

      await refreshData();
      setActiveDoc(file.name);
    } catch (err) {
      setError(err.message || "Ingestion failed");
    } finally {
      setUploading(false);
    }
  };

  const handleFileUpload = (event) => {
    const file = event.target.files[0];
    if (file) {
      uploadFile(file);
    }
  };

  // Document Deletion handler
  const handleDeleteDocument = async (filename, e) => {
    e.stopPropagation(); // Avoid selecting document when clicking trash icon
    if (!confirm(`Are you sure you want to delete "${filename}"?`)) return;

    try {
      const response = await fetch(`${API_URL}/ingest/document/${filename}`, {
        method: "DELETE",
      });

      if (response.ok) {
        if (activeDoc === filename) {
          setActiveDoc(null);
        }
        await refreshData();
      }
    } catch (err) {
      console.error("Deletion failed:", err);
    }
  };

  // Reusable core query SSE stream runner
  const runQuery = async (questionText) => {
    if (!questionText || streaming || !activeDoc) return;

    setInputText("");
    setError(null);
    setStreaming(true);

    // 1. Add User Message
    setMessages(prev => [...prev, { sender: "user", text: questionText }]);

    // 2. Add empty AI Placeholder Message
    setMessages(prev => [...prev, { sender: "ai", text: "", citations: [] }]);

    try {
      const response = await fetch(`${API_URL}/query/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: questionText,
          filter_filename: activeDoc,
          top_k: 20,
          final_k: 5
        })
      });

      if (!response.ok) {
        throw new Error("HTTP error " + response.status);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            try {
              const eventData = JSON.parse(line.substring(6));
              
              if (eventData.event === "citations") {
                setMessages(prev => {
                  const copy = [...prev];
                  copy[copy.length - 1].citations = eventData.citations || [];
                  return copy;
                });
              } else if (eventData.event === "content") {
                setMessages(prev => {
                  const copy = [...prev];
                  copy[copy.length - 1].text += eventData.text || "";
                  return copy;
                });
              } else if (eventData.event === "error") {
                throw new Error(eventData.error);
              }
            } catch (jsonErr) {
              console.error("JSON parse error on SSE stream line:", line, jsonErr);
            }
          }
        }
      }
    } catch (err) {
      setMessages(prev => {
        const copy = [...prev];
        copy[copy.length - 1].error = err.message || "Failed to stream response";
        return copy;
      });
    } finally {
      setStreaming(false);
      refreshData(); // Refresh DB stats
    }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!inputText.trim()) return;
    runQuery(inputText.trim());
  };

  const handleCopyText = (text, index) => {
    navigator.clipboard.writeText(text).then(() => {
      setCopiedIndex(index);
      setTimeout(() => setCopiedIndex(null), 2000);
    }).catch(err => {
      console.error("Failed to copy text: ", err);
    });
  };

  const handleClearChat = () => {
    if (confirm("Are you sure you want to clear the conversation history?")) {
      setMessages([]);
    }
  };

  const toggleCitation = (msgIndex, citIndex) => {
    const key = `${msgIndex}-${citIndex}`;
    setExpandedCitations(prev => ({
      ...prev,
      [key]: !prev[key]
    }));
  };

  const toggleDebugPanel = (msgIndex) => {
    setShowDebugPanel(prev => ({
      ...prev,
      [msgIndex]: !prev[msgIndex]
    }));
    if (!activeDebugTab[msgIndex]) {
      setActiveDebugTab(prev => ({
        ...prev,
        [msgIndex]: "final"
      }));
    }
  };

  const getRelevanceClass = (score) => {
    if (score >= 0.75) return "relevance-high";
    if (score >= 0.60) return "relevance-medium";
    return "relevance-low";
  };

  const getRelevanceLabel = (score) => {
    if (score >= 0.75) return "High Match";
    if (score >= 0.60) return "Mid Match";
    return "Low Match";
  };

  return (
    <div className="app-container">
      {/* Global Drag & Drop upload overlay */}
      {isDragging && (
        <div className="drag-drop-overlay">
          <div className="drag-drop-content">
            <UploadCloud size={48} className="drag-drop-icon animate-bounce" color="var(--color-indigo)" />
            <h2>Drop your file to upload!</h2>
            <p>We'll ingest it and index it into Qdrant automatically.</p>
          </div>
        </div>
      )}

      {/* Sidebar mobile overlay background */}
      {showSidebarMobile && (
        <div className="sidebar-overlay" onClick={() => setShowSidebarMobile(false)}></div>
      )}

      {/* Sidebar Panel */}
      <aside className={`sidebar ${showSidebarMobile ? "open" : ""}`}>
        <div className="sidebar-top">
          <div className="sidebar-header">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", width: "100%" }}>
              <h1 className="brand-title">
                <Sparkles className="animate-pulse" color="#6366f1" size={24} />
                RAG Engine
              </h1>
              <button 
                className="sidebar-close-btn" 
                onClick={() => setShowSidebarMobile(false)}
                aria-label="Close sidebar"
              >
                <X size={18} />
              </button>
            </div>
            <div className="brand-subtitle">Interactive Platform</div>
          </div>

          {/* Upload card */}
          <div className="upload-card" onClick={() => fileInputRef.current?.click()}>
            <input 
              type="file" 
              ref={fileInputRef} 
              style={{ display: "none" }} 
              onChange={handleFileUpload}
              accept=".pdf,.txt,.docx,.xlsx,.xls"
            />
            {uploading ? (
              <RefreshCw className="animate-spin upload-icon" color="#8b5cf6" size={32} />
            ) : (
              <UploadCloud className="upload-icon" size={32} />
            )}
            <div className="upload-title">
              {uploading ? "Ingesting Document..." : "Upload Document"}
            </div>
            <div className="upload-subtitle">Supports PDF, TXT, DOCX, XLSX files</div>
          </div>

          {/* Document selection list */}
          <div className="doc-section-title">
            <span>Select Document</span>
            <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
              ({documents.length} files)
            </span>
          </div>
          
          <div className="doc-list">
            {documents.length === 0 ? (
              <div style={{ textAlign: "center", padding: "16px", color: "var(--text-muted)", fontSize: "0.8rem" }}>
                No documents ingested yet. Upload one to start!
              </div>
            ) : (
              documents.map((doc, i) => (
                <div 
                  key={i} 
                  className={`doc-item ${activeDoc === doc ? "active" : ""}`}
                  onClick={() => {
                    setActiveDoc(doc);
                    setShowSidebarMobile(false); // Close sidebar on mobile after selecting doc
                  }}
                >
                  <div className="doc-info">
                    <FileText size={16} color={activeDoc === doc ? "#6366f1" : "var(--text-muted)"} />
                    <span className="doc-name" title={doc}>{doc}</span>
                  </div>
                  <button 
                    className="delete-btn"
                    onClick={(e) => handleDeleteDocument(doc, e)}
                    title="Delete Document"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Database Stats Widget */}
        <div className="stats-widget">
          <div className="stats-title">
            <Database size={12} style={{ marginRight: "6px", verticalAlign: "middle" }} />
            Vector Database Stats
          </div>
          <div className="stats-grid">
            <div className="stat-box">
              <span className="stat-value">{stats.points_count}</span>
              <span className="stat-label">Vector Chunks</span>
            </div>
            <div className="stat-box">
              <span className="stat-value">{documents.length}</span>
              <span className="stat-label">Documents</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="main-chat">
        {/* Chat header status bar */}
        <header className="chat-header">
          <button 
            className="mobile-menu-btn" 
            onClick={() => setShowSidebarMobile(true)}
            aria-label="Open sidebar"
          >
            <Menu size={20} />
          </button>

          <div className="chat-header-info">
            <div className="status-dot"></div>
            <div>
              <div style={{ fontSize: "0.9rem", fontWeight: 600 }}>
                {activeDoc ? activeDoc : "No Document Selected"}
              </div>
              <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                {activeDoc ? "RAG Model Ready" : "Please select a target document from the sidebar to query"}
              </div>
            </div>
          </div>
          
          <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
            {error && (
              <div style={{ display: "flex", alignItems: "center", gap: "6px", color: "var(--color-rose)", fontSize: "0.8rem" }}>
                <AlertTriangle size={14} />
                {error}
              </div>
            )}
            {messages.length > 0 && (
              <button 
                className="clear-chat-btn"
                onClick={handleClearChat}
                title="Clear Conversation"
              >
                <RotateCcw size={14} />
                <span>Clear Chat</span>
              </button>
            )}
          </div>
        </header>

        {/* Messages Stream viewport */}
        <div className="chat-messages">
          {messages.length === 0 ? (
            <div className="welcome-screen">
              <div className="welcome-avatar-wrapper">
                <div className="welcome-avatar">
                  <Bot size={44} color="var(--color-indigo)" />
                </div>
              </div>
              
              {activeDoc ? (
                <>
                  <h2 className="welcome-title">Ask your Document!</h2>
                  <p className="welcome-subtitle">
                    I'm connected to <strong style={{ color: "#fff" }}>{activeDoc}</strong>. Ask any question or click a suggested prompt card below to explore its contents instantly.
                  </p>
                  
                  <div className="suggestion-cards-grid">
                    <button className="suggestion-card" onClick={() => runQuery(`Summarize the main themes and arguments of "${activeDoc}"`)}>
                      <span className="suggestion-icon">📝</span>
                      <div className="suggestion-details">
                        <span className="suggestion-title">Summarize Document</span>
                        <span className="suggestion-desc">Get a high-level overview of the key topics</span>
                      </div>
                    </button>
                    
                    <button className="suggestion-card" onClick={() => runQuery(`What are the key facts, findings, or numbers in "${activeDoc}"?`)}>
                      <span className="suggestion-icon">📊</span>
                      <div className="suggestion-details">
                        <span className="suggestion-title">Extract Key Facts</span>
                        <span className="suggestion-desc">Pull out important facts and data points</span>
                      </div>
                    </button>
                    
                    <button className="suggestion-card" onClick={() => runQuery(`List and define the core terms and definitions used in "${activeDoc}"`)}>
                      <span className="suggestion-icon">🔑</span>
                      <div className="suggestion-details">
                        <span className="suggestion-title">Definitions & Glossary</span>
                        <span className="suggestion-desc">List definitions and technical jargon</span>
                      </div>
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <h2 className="welcome-title">Interactive RAG Engine</h2>
                  <p className="welcome-subtitle">
                    Select a document from the sidebar or upload a new PDF, TXT, DOCX, or XLSX file to start querying.
                  </p>
                  <div className="upload-guide-card" onClick={() => fileInputRef.current?.click()}>
                    <UploadCloud size={24} color="var(--color-indigo)" />
                    <span>Upload PDF, TXT, DOCX, or XLSX to get started</span>
                  </div>
                </>
              )}
            </div>
          ) : (
            messages.map((msg, i) => (
              <div key={i} className={`message-bubble-container ${msg.sender}`}>
                <div className="message-avatar">
                  {msg.sender === "user" ? <User size={16} /> : <Bot size={16} />}
                </div>
                
                <div className={`message-bubble ${msg.sender}`}>
                  <div className="message-bubble-header">
                    <span className="message-sender-name">
                      {msg.sender === "user" ? "You" : "RAG Assistant"}
                    </span>
                    {msg.text && (
                      <button 
                        className="copy-btn" 
                        onClick={() => handleCopyText(msg.text, i)}
                        title="Copy message"
                      >
                        {copiedIndex === i ? <Check size={12} color="var(--color-emerald)" /> : <Copy size={12} />}
                      </button>
                    )}
                  </div>
                  
                  {msg.error && !msg.text ? (
                    <div className="error-message-box">
                      <AlertTriangle className="error-icon" size={18} />
                      <div>
                        <div className="error-title">Query Failed</div>
                        <div className="error-desc">{msg.error}</div>
                      </div>
                    </div>
                  ) : (
                    <>
                      {msg.text === "" && msg.sender === "ai" ? (
                        <div className="typing-indicator">
                          <span></span>
                          <span></span>
                          <span></span>
                        </div>
                      ) : (
                        <div 
                          className="message-content markdown-content"
                          dangerouslySetInnerHTML={{ 
                            __html: msg.sender === "user" 
                              ? msg.text 
                              : renderResponseText(msg.text) 
                          }}
                        />
                      )}
                      
                      {/* Error inline block if it failed mid-stream */}
                      {msg.error && msg.text && (
                        <div style={{ color: "var(--color-rose)", fontSize: "0.85rem", padding: "8px 12px", background: "rgba(244, 63, 94, 0.05)", border: "1px solid rgba(244, 63, 94, 0.15)", borderRadius: "var(--radius-sm)", marginTop: "4px" }}>
                          <strong>Stream Interrupted:</strong> {msg.error}
                        </div>
                      )}
                    </>
                  )}
                  
                  {/* Message citations bottom overlay */}
                  {msg.sender === "ai" && msg.citations && (
                    <div style={{ marginTop: "12px", width: "100%" }}>
                      <button 
                        className="inspect-btn"
                        onClick={() => toggleDebugPanel(i)}
                      >
                        <Sparkles size={14} color="#a5b4fc" />
                        {showDebugPanel[i] ? "Hide Pipeline Inspector" : "🔍 Inspect Retrieval & Reranking"}
                      </button>
                      
                      {showDebugPanel[i] && (
                        <div className="debugger-panel">
                          {/* Step timeline */}
                          <div className="pipeline-timeline">
                            <div className="timeline-step active">
                              <span>🔍</span> Search DB (Top K)
                            </div>
                            <div className="timeline-connector active"></div>
                            <div className="timeline-step active">
                              <span>⚖️</span> Score Merge & Filter
                            </div>
                            <div className="timeline-connector active"></div>
                            <div className="timeline-step active">
                              <span>🤖</span> LLM Answer
                            </div>
                          </div>
                          
                          {/* Tabs header */}
                          <div className="debugger-tabs-header">
                            <button 
                              type="button"
                              className={`debugger-tab-btn ${activeDebugTab[i] === "final" ? "active" : ""}`}
                              onClick={() => setActiveDebugTab(prev => ({ ...prev, [i]: "final" }))}
                            >
                              🎯 Used Context ({(msg.citations.final_results || []).length})
                            </button>
                            <button 
                              type="button"
                              className={`debugger-tab-btn ${activeDebugTab[i] === "vector" ? "active" : ""}`}
                              onClick={() => setActiveDebugTab(prev => ({ ...prev, [i]: "vector" }))}
                            >
                              📐 Vector DB Hits ({(msg.citations.vector_results || []).length})
                            </button>
                            <button 
                              type="button"
                              className={`debugger-tab-btn ${activeDebugTab[i] === "bm25" ? "active" : ""}`}
                              onClick={() => setActiveDebugTab(prev => ({ ...prev, [i]: "bm25" }))}
                            >
                              📝 Keyword Hits ({(msg.citations.bm25_results || []).length})
                            </button>
                          </div>
                          
                          {/* Tab contents */}
                          <div className="debugger-tab-content">
                            {activeDebugTab[i] === "final" && (
                              !(msg.citations.final_results && msg.citations.final_results.length > 0) ? (
                                <div className="no-matches-msg">
                                  <AlertTriangle size={16} style={{ marginBottom: "6px" }} />
                                  <div>No chunks passed the 35% relevance threshold for this query. The model refused to answer to avoid hallucinating.</div>
                                </div>
                              ) : (
                                msg.citations.final_results.map((cit, idx) => (
                                  <div key={idx} className="debugger-chunk-card">
                                    <div className="debugger-chunk-header">
                                      <div className="chunk-card-left">
                                        <span>📄</span>
                                        <span style={{ fontWeight: 600 }}>{cit.filename}</span>
                                        <span style={{ color: "var(--text-muted)", fontSize: "0.7rem" }}>(Chunk #{idx + 1})</span>
                                      </div>
                                      <div className="chunk-card-right">
                                        <div className="similarity-bar-container">
                                          <div className="similarity-bar-track">
                                            <div 
                                              className={`similarity-bar-fill ${getRelevanceClass(cit.relevance_score)}`}
                                              style={{ width: `${Math.min(100, cit.relevance_score * 100)}%` }}
                                            ></div>
                                          </div>
                                          <span className={`citation-relevance ${getRelevanceClass(cit.relevance_score)}`}>
                                            {getRelevanceLabel(cit.relevance_score)}
                                          </span>
                                        </div>
                                        <span style={{ fontWeight: 700, minWidth: "36px", textAlign: "right" }}>
                                          {(cit.relevance_score * 100).toFixed(0)}%
                                        </span>
                                      </div>
                                    </div>
                                    <div className="chunk-text-content final-used">
                                      {cit.text}
                                    </div>
                                  </div>
                                ))
                              )
                            )}
                            
                            {activeDebugTab[i] === "vector" && (
                              !(msg.citations.vector_results && msg.citations.vector_results.length > 0) ? (
                                <div className="no-matches-msg">No semantic matches found in vector index.</div>
                              ) : (
                                msg.citations.vector_results.map((cit, idx) => (
                                  <div key={idx} className="debugger-chunk-card">
                                    <div className="debugger-chunk-header">
                                      <div className="chunk-card-left">
                                        <span>📐</span>
                                        <span style={{ fontWeight: 600 }}>{cit.filename}</span>
                                        <span style={{ color: "var(--text-muted)", fontSize: "0.7rem" }}>(Score: {cit.score.toFixed(4)})</span>
                                      </div>
                                      <div className="chunk-card-right">
                                        <div className="similarity-bar-container">
                                          <div className="similarity-bar-track">
                                            <div 
                                              className={`similarity-bar-fill ${getRelevanceClass(cit.score)}`}
                                              style={{ width: `${Math.min(100, cit.score * 100)}%` }}
                                            ></div>
                                          </div>
                                          <span className={`citation-relevance ${getRelevanceClass(cit.score)}`}>
                                            {getRelevanceLabel(cit.score)}
                                          </span>
                                        </div>
                                        <span style={{ fontWeight: 700, minWidth: "36px", textAlign: "right" }}>
                                          {(cit.score * 100).toFixed(0)}%
                                        </span>
                                      </div>
                                    </div>
                                    <div className="chunk-text-content">
                                      {cit.text}
                                    </div>
                                    {cit.score < 0.35 ? (
                                      <div style={{ fontSize: "0.75rem", color: "var(--color-rose)", display: "flex", alignItems: "center", gap: "4px", marginTop: "4px" }}>
                                        <AlertTriangle size={12} />
                                        <span>Rejected: Score {(cit.score * 100).toFixed(0)}% is below 35% similarity threshold.</span>
                                      </div>
                                    ) : (
                                      <div style={{ fontSize: "0.75rem", color: "var(--color-emerald)", display: "flex", alignItems: "center", gap: "4px", marginTop: "4px" }}>
                                        <span>Accepted: Cosine similarity score passed initial threshold filters.</span>
                                      </div>
                                    )}
                                  </div>
                                ))
                              )
                            )}
                            
                            {activeDebugTab[i] === "bm25" && (
                              !(msg.citations.bm25_results && msg.citations.bm25_results.length > 0) ? (
                                <div className="no-matches-msg">No keyword matches found (BM25 scored 0).</div>
                              ) : (
                                msg.citations.bm25_results.map((cit, idx) => (
                                  <div key={idx} className="debugger-chunk-card">
                                    <div className="debugger-chunk-header">
                                      <div className="chunk-card-left">
                                        <span>📝</span>
                                        <span style={{ fontWeight: 600 }}>{cit.filename}</span>
                                        <span style={{ color: "var(--text-muted)", fontSize: "0.7rem" }}>(BM25 Raw Term Score: {cit.score.toFixed(2)})</span>
                                      </div>
                                      <div className="chunk-card-right">
                                        <span className="citation-relevance relevance-high" style={{ backgroundColor: "rgba(99, 102, 241, 0.1)", color: "var(--color-indigo)", borderColor: "rgba(99, 102, 241, 0.2)" }}>
                                          Term Frequency Match
                                        </span>
                                      </div>
                                    </div>
                                    <div className="chunk-text-content">
                                      {cit.text}
                                    </div>
                                  </div>
                                ))
                              )
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          {streaming && messages[messages.length - 1]?.text === "" && (
            <div className="message-bubble-container ai">
              <div className="message-avatar">
                <Bot size={16} />
              </div>
              <div className="message-bubble ai">
                <div className="message-bubble-header">
                  <span className="message-sender-name">RAG Assistant</span>
                </div>
                <div className="message-content">
                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Bar form */}
        <div className="chat-input-container">
          <form onSubmit={handleSend} className="chat-input-wrapper">
            <input 
              type="text" 
              className="chat-input"
              placeholder={activeDoc ? `Ask a question about "${activeDoc}"...` : "Select a document in the sidebar to ask a question..."}
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              disabled={streaming || !activeDoc}
            />
            <button 
              type="submit" 
              className="send-btn"
              disabled={!inputText.trim() || streaming || !activeDoc}
            >
              <Send size={16} />
            </button>
          </form>
        </div>
      </main>
    </div>
  );
}
