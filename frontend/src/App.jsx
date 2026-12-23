
import { useEffect, useRef, useState } from 'react'
import './App.css'
import Auth from './Auth'
import { api } from './api'

function App() {
  const [activeNav, setActiveNav] = useState('Overview')
  const [documents, setDocuments] = useState([])
  const [selectedDocumentId, setSelectedDocumentId] = useState('')
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [search, setSearch] = useState('')
  const fileInput = useRef(null)
  const [user, setUser] = useState(null)
  const [authLoading, setAuthLoading] = useState(true)

  async function loadDocuments() {
    const result = await api.listDocuments()
    setDocuments(result.items || [])
  }

  useEffect(() => {
    async function verifySession() {
      const token = sessionStorage.getItem('nexora_access_token')

      if (!token) {
        setAuthLoading(false)
        return
      }

      try {
        const currentUser = await api.me()
        setUser(currentUser)

        try {
          await loadDocuments()
        } catch (error) {
          console.error('Failed to load documents:', error)
        }
      } catch {
        sessionStorage.removeItem('nexora_access_token')
        setUser(null)
      } finally {
        setAuthLoading(false)
      }
    }

    verifySession()
  }, [])

  async function handleLogin() {
    const currentUser = await api.me()
    setUser(currentUser)

    try {
      await loadDocuments()
    } catch (error) {
      console.error('Failed to load documents:', error)
    }
  }

  function handleLogout() {
    sessionStorage.removeItem('nexora_access_token')
    setUser(null)
  }

  const filteredDocuments = documents.filter((doc) =>
    doc.filename.toLowerCase().includes(search.toLowerCase())
  )

  async function handleFileSelect(event) {
    const files = Array.from(event.target.files || [])

    const pdfFiles = files.filter(
      (file) => file.type === 'application/pdf'
    )

    if (pdfFiles.length === 0) {
      alert('Please select a PDF file.')
      event.target.value = ''
      return
    }

    const oversizedFiles = pdfFiles.filter(
      (file) => file.size > 10 * 1024 * 1024
    )

    if (oversizedFiles.length > 0) {
      alert('Each PDF file must be 10 MB or smaller.')
      event.target.value = ''
      return
    }

    try {
      for (const file of pdfFiles) {
        await api.uploadDocument(file)
      }

      await loadDocuments()
      alert('PDF upload completed successfully.')
    } catch (error) {
      alert(`Upload failed: ${error.message}`)
    } finally {
      event.target.value = ''
    }
  }

  async function handleAsk(event) {
    event.preventDefault()
    const trimmedQuestion = question.trim()

    if (!trimmedQuestion) return

    setMessages((previous) => [
      ...previous,
      { role: 'user', content: trimmedQuestion },
    ])

    setQuestion('')

    try {
      const result = await api.ask(
        trimmedQuestion,
        null,
        selectedDocumentId || null,
      )

      setMessages((previous) => [
        ...previous,
        {
          role: 'assistant',
          content: result.answer,
          sources: result.sources || [],
        },
      ])
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: 'assistant',
          content: `Request failed: ${error.message}`,
          sources: [],
        },
      ])
    }
  }

  if (authLoading) {
    return <div className="auth-page">Loading Nexora...</div>
  }

  if (!user) {
    return <Auth onLogin={handleLogin} />
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">N</div>
          <div>
            <span className="brand-name">
              nexora<span>ai</span>
            </span>
            <span className="brand-caption">
              INTELLIGENCE WORKSPACE
            </span>
          </div>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav className="nav-menu">
          {[
            ['Overview', '◫'],
            ['Documents', '▤'],
            ['AI Assistant', '✧'],
          ].map(([label, icon]) => (
            <button
              key={label}
              className={`nav-item ${activeNav === label ? 'active' : ''}`}
              onClick={() => setActiveNav(label)}
            >
              <span className="nav-icon">{icon}</span>
              {label}
              {label === 'Documents' && (
                <span className="nav-count">{documents.length}</span>
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="storage-card">
            <div className="storage-heading">
              <span>Storage</span>
              <span>Local workspace</span>
            </div>
            <div className="storage-track">
              <div className="storage-progress" />
            </div>
            <p>Document storage overview</p>
          </div>

          <div className="profile">
            <div className="avatar">P</div>
            <div className="profile-info">
              <strong>{user.email}</strong>
              <span>Personal workspace</span>
            </div>
            <button
              className="more-button"
              onClick={handleLogout}
              title="Sign out"
            >
              Logout
            </button>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> <strong>{activeNav}</strong>
          </div>

          <div className="topbar-right">
            <span className="system-status">
              <span className="status-dot" /> Local environment
            </span>
            <button className="help-button" title="Help">?</button>
          </div>
        </header>

        <div className="dashboard">

          {/* OVERVIEW HEADER AND STATISTICS */}
          {activeNav === 'Overview' && (
            <>
              <section className="welcome-section">
                <div>
                  <div className="eyebrow">
                    YOUR AI KNOWLEDGE HUB
                  </div>
                  <h1>
                    Good morning. <span>Welcome to Nexora.</span>
                  </h1>
                  <p>
                    Turn your documents into knowledge.
                    Ask questions and discover insights.
                  </p>
                </div>
                <div className="date-chip">
                  ✧ &nbsp; AI-powered workspace
                </div>
              </section>

              <section className="stats-grid">
                <div className="stat-card">
                  <div className="stat-top">
                    <span>Total documents</span>
                    <span className="stat-icon purple">▤</span>
                  </div>
                  <div className="stat-value">
                    {documents.length}
                  </div>
                  <div className="stat-foot">
                    Documents in this workspace
                  </div>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <span>Ready documents</span>
                    <span className="stat-icon green">✓</span>
                  </div>
                  <div className="stat-value">
                    {documents.filter(
                      (doc) => doc.status === 'ready'
                    ).length}
                  </div>
                  <div className="stat-foot">
                    Available for AI retrieval
                  </div>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <span>AI conversations</span>
                    <span className="stat-icon blue">✧</span>
                  </div>
                  <div className="stat-value">
                    {messages.filter(
                      (m) => m.role === 'user'
                    ).length}
                  </div>
                  <div className="stat-foot">
                    Questions in this session
                  </div>
                </div>
              </section>
            </>
          )}

          {/* DOCUMENTS AND AI ASSISTANT WORKSPACE */}
          <section
            className={`workspace-grid ${
              activeNav !== 'Overview' ? 'single-panel' : ''
            }`}
          >

            {/* DOCUMENT LIBRARY */}
            {activeNav !== 'AI Assistant' && (
              <div className="panel documents-panel">
                <div className="panel-heading">
                  <h2>Document library</h2>
                  <p>Manage your knowledge sources</p>
                </div>

                <button
                  className="secondary-button"
                  onClick={() => setActiveNav('Documents')}
                >
                  View all <span>→</span>
                </button>

                <div
                  className="upload-zone"
                  onClick={() => fileInput.current?.click()}
                >
                  <input
                    ref={fileInput}
                    type="file"
                    accept=".pdf,application/pdf"
                    multiple
                    hidden
                    onChange={handleFileSelect}
                  />

                  <div className="upload-icon">↑</div>
                  <strong>Upload your documents</strong>
                  <span>Choose PDF files from your computer</span>

                  <button
                    className="primary-button"
                    type="button"
                  >
                    Browse files
                  </button>

                  <small>
                    PDF format supported · Maximum 10 MB per file
                  </small>
                </div>

                <div className="documents-toolbar">
                  <h3>Recent documents</h3>
                  <input
                    className="search-input"
                    placeholder="Search documents..."
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                  />
                </div>

                <div className="document-list">
                  {filteredDocuments.length === 0 ? (
                    <p className="empty-state">
                      No matching documents found.
                    </p>
                  ) : (
                    filteredDocuments.map((doc) => (
                      <div
                        className="document-row"
                        key={doc.id}
                      >
                        <div className="file-icon">PDF</div>

                        <div className="file-details">
                          <strong>{doc.filename}</strong>
                          <span>{doc.content_type}</span>
                        </div>

                        <span
                          className={`file-status ${
                            doc.status === 'ready'
                              ? 'ready'
                              : 'selected'
                          }`}
                        >
                          <span /> {doc.status}
                        </span>

                        <button
                          className="more-button"
                          title="More options"
                        >
                          •••
                        </button>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}

            {/* AI ASSISTANT */}
            {activeNav !== 'Documents' && (
              <div className="panel assistant-panel">
                <div className="assistant-heading">
                  <div className="assistant-symbol">✧</div>

                  <div>
                    <h2>Nexora AI Assistant</h2>
                    <p>Your intelligent document companion</p>
                  </div>

                  <span
                    className="online-indicator"
                    title="Connected assistant"
                  />
                </div>

                <div className="document-selector">
                  <label htmlFor="document-select">Search within document</label>
                  <select
                    id="document-select"
                    value={selectedDocumentId}
                    onChange={(event) => setSelectedDocumentId(event.target.value)}
                  >
                    <option value="">All documents</option>
                    {documents
                      .filter((document) => document.status === 'ready')
                      .map((document) => (
                        <option key={document.id} value={document.id}>
                          {document.filename}
                        </option>
                      ))}
                  </select>
                </div>

                <div className="chat-body">
                  {messages.length === 0 ? (
                    <div className="assistant-welcome">
                      <div className="welcome-sparkle">✧</div>
                      <h3>What would you like to know?</h3>
                      <p>
                        Ask questions about your documents and let AI
                        help you find answers.
                      </p>

                      <div className="suggestion-label">
                        TRY ASKING
                      </div>

                      {[
                        'Summarize my documents',
                        'What are the key findings?',
                        'Find important information',
                      ].map((suggestion) => (
                        <button
                          className="suggestion"
                          key={suggestion}
                          onClick={() => setQuestion(suggestion)}
                        >
                          {suggestion}<span>↗</span>
                        </button>
                      ))}
                    </div>
                  ) : (
                    <div className="message-list">
                      {messages.map((message, index) => (
                        <div
                          className={`message ${message.role}`}
                          key={index}
                        >
                          <span className="message-label">
                            {message.role === 'user'
                              ? 'You'
                              : '✧ Nexora AI'}
                          </span>

                          <p>{message.content}</p>

                          {message.role === 'assistant' &&
                            message.sources?.length > 0 && (
                              <div className="message-sources">
                                <strong>
                                  Sources ({message.sources.length})
                                </strong>

                                {message.sources.map(
                                  (source, sourceIndex) => (
                                    <div
                                      className="source-item"
                                      key={`${source.document_id}-${source.chunk_index}`}
                                    >
                                      <strong>
                                        Source {sourceIndex + 1}
                                      </strong>
                                      <span>
                                        Document: {source.document_id}
                                      </span>
                                      <span>
                                        Chunk: {source.chunk_index}
                                      </span>
                                      <p>{source.text}</p>
                                    </div>
                                  )
                                )}
                              </div>
                            )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <form
                  className="chat-form"
                  onSubmit={handleAsk}
                >
                  <input
                    value={question}
                    onChange={(event) =>
                      setQuestion(event.target.value)
                    }
                    placeholder="Ask anything about your documents..."
                  />
                  <button type="submit" aria-label="Send question">
                    ↑
                  </button>
                </form>

                <div className="chat-disclaimer">
                  Responses are generated by Nexora AI using your connected backend.
                </div>
              </div>
            )}

          </section>

          {/* FOOTER */}
          {activeNav === 'Overview' && (
            <footer className="dashboard-footer">
              <span>© 2026 Nexora AI</span>
              <span>Built for intelligent document discovery</span>
            </footer>
          )}

        </div>
      </main>
    </div>
  )
}

export default App
