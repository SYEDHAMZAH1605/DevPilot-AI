import { useState } from 'react'
import {
  ArrowUp,
  Check,
  ChevronDown,
  CircleHelp,
  Copy,
  MoreHorizontal,
  Paperclip,
  Plus,
  Sparkles,
  WandSparkles,
} from 'lucide-react'

function AssistantPanel({ project }) {
  const [draft, setDraft] = useState('')
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      content: `Hey Hamza! I’m ready to help with ${project?.name ?? 'your project'}. What would you like to work on?`,
      time: 'Just now',
    },
  ])
  const [copied, setCopied] = useState(false)

  function sendMessage(event) {
    event.preventDefault()
    const content = draft.trim()
    if (!content) return

    setMessages((currentMessages) => [
      ...currentMessages,
      { id: `message-${Date.now()}`, role: 'user', content, time: 'Just now' },
      {
        id: `preview-${Date.now()}`,
        role: 'notice',
        content: 'AI responses are not connected in this preview. Your message has not been sent to a model.',
        time: 'Preview',
      },
    ])
    setDraft('')
  }

  async function copyMessage(content) {
    try {
      await navigator.clipboard.writeText(content)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
    } catch (error) {
      console.error('Unable to copy assistant message.', error)
    }
  }

  return (
    <section className="assistant-panel">
      <div className="panel-heading assistant-heading">
        <div className="assistant-title">
          <span className="assistant-avatar"><Sparkles size={15} /></span>
          <div>
            <h2>AI Assistant</h2>
            <span><span className="online-dot" /> Preview mode</span>
          </div>
        </div>
        <button className="icon-button" type="button" aria-label="Assistant options">
          <MoreHorizontal size={18} />
        </button>
      </div>

      <button className="model-select" type="button">
        <span className="model-orb">✦</span>
        <span>Gemini 2.5 Pro</span>
        <span className="model-label">PREVIEW</span>
        <ChevronDown size={14} />
      </button>

      <div className="assistant-context">
        <span className="context-project"><span className="context-project-dot" /> {project?.name ?? 'No project selected'}</span>
        <span className="context-divider" />
        <span>Context on</span>
        <CircleHelp size={13} />
      </div>

      <div className="conversation">
        <div className="conversation-date"><span /> TODAY <span /></div>
        {messages.map((message) => (
          <div className={`chat-message chat-message--${message.role}`} key={message.id}>
            {message.role === 'assistant' && (
              <span className="chat-avatar"><Sparkles size={12} /></span>
            )}
            <div className="chat-message-content">
              {message.role === 'notice' && <span className="preview-notice-icon"><CircleHelp size={13} /></span>}
              <p>{message.content}</p>
              <span className="chat-time">{message.time}</span>
              {message.role === 'assistant' && (
                <button
                  type="button"
                  className="copy-message"
                  aria-label={copied ? 'Copied' : 'Copy message'}
                  onClick={() => copyMessage(message.content)}
                >
                  {copied ? <Check size={13} /> : <Copy size={13} />}
                </button>
              )}
            </div>
          </div>
        ))}

        {messages.length === 1 && (
          <div className="suggestion-group">
            <span className="suggestion-label"><WandSparkles size={12} /> TRY ASKING</span>
            <button type="button" onClick={() => setDraft('Review the latest changes in this project')}>
              Review my latest changes <span>↗</span>
            </button>
            <button type="button" onClick={() => setDraft('Help me plan the next feature')}>
              Help me plan a feature <span>↗</span>
            </button>
          </div>
        )}
      </div>

      <form className="assistant-composer" onSubmit={sendMessage}>
        <textarea
          className="assistant-input"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Ask anything about your code..."
          rows={2}
          aria-label="Message the AI assistant"
        />
        <div className="composer-toolbar">
          <div className="composer-actions">
            <button type="button" className="composer-icon" aria-label="Add attachment">
              <Paperclip size={15} />
            </button>
            <button type="button" className="composer-icon" aria-label="Add context">
              <Plus size={15} />
            </button>
            <span className="composer-context">Add context</span>
          </div>
          <button className="send-button" type="submit" disabled={!draft.trim()} aria-label="Send message">
            <ArrowUp size={16} />
          </button>
        </div>
        <p className="composer-disclaimer">Preview only · Messages stay in this browser</p>
      </form>
    </section>
  )
}

export default AssistantPanel
