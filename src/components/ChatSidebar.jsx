import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { getApiErrorMessage } from '../apiErrors.js'
import './ChatSidebar.css'

const starterMessages = [
  {
    id: 1,
    sender: 'assistant',
    text: 'Hi, I am your HealthTwin guide. I can help you understand the signals in your model.',
  },
  {
    id: 2,
    sender: 'assistant',
    text: 'Try asking: “What is driving my risk score?”',
  },
]

const quickPrompts = ['Explain my score', 'What should I focus on?', 'What affects my score?']

function ChatSidebar({ profile, results, treatment }) {
  const [messages, setMessages] = useState(starterMessages)
  const [draft, setDraft] = useState('')
  const [isSending, setIsSending] = useState(false)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isSending])

  async function sendMessage(message = draft) {
    const trimmed = message.trim()
    if (!trimmed || isSending) return
    const userMessage = { id: Date.now(), sender: 'user', text: trimmed }
    const history = messages.map(({ sender, text }) => ({ sender, text }))
    setMessages((current) => [...current, userMessage])
    setDraft('')
    setIsSending(true)
    try {
      const response = await fetch('http://localhost:8000/api/chat', {
        body: JSON.stringify({ message: trimmed, history, profile, results, treatment }),
        headers: { 'Content-Type': 'application/json' },
        method: 'POST',
      })
      if (!response.ok) throw new Error(await getApiErrorMessage(response, 'Chat request failed'))
      const data = await response.json()
      setMessages((current) => [...current, { id: Date.now() + 1, sender: 'assistant', text: data.reply }])
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to reach the HealthTwin assistant.'
      setMessages((current) => [...current, { id: Date.now() + 1, sender: 'assistant', text: `Request failed: ${message}` }])
    } finally {
      setIsSending(false)
    }
  }

  return (
    <aside className="chat-sidebar">
      <div className="chat-heading">
        <div className="chat-title-row">
          <span className="chat-avatar">✦</span>
          <div>
            <span className="section-kicker">HealthTwin guide</span>
            <h2>Ask your helper</h2>
          </div>
        </div>
        <span className="chat-status"><i /> {isSending ? 'Thinking' : 'Ready'}</span>
      </div>

      <div className="chat-messages" aria-live="polite">
        {messages.map((message) => (
          <div className={`chat-message ${message.sender}`} key={message.id}>
            <ReactMarkdown>{message.text}</ReactMarkdown>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      <div className="quick-prompts">
        <span>Quick questions</span>
        {quickPrompts.map((prompt) => (
          <button disabled={isSending} key={prompt} type="button" onClick={() => sendMessage(prompt)}>{prompt}</button>
        ))}
      </div>

      <form className="chat-composer" onSubmit={(event) => { event.preventDefault(); sendMessage() }}>
        <input aria-label="Ask HealthTwin" disabled={isSending} placeholder={isSending ? 'Waiting for a response...' : 'Ask anything...'} value={draft} onChange={(event) => setDraft(event.target.value)} />
        <button aria-label="Send message" disabled={isSending} type="submit">↗</button>
      </form>
      <p className="chat-disclaimer">Helper responses are informational and not medical advice.</p>
    </aside>
  )
}

export default ChatSidebar
