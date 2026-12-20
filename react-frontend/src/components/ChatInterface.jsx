import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Send, Bot, User, Code, AlertTriangle, Loader2 } from 'lucide-react';
import { askAgent } from '../services/api';
import './ChatInterface.css';

const extractCodeMeta = (children) => {
  const child = React.Children.toArray(children)[0];
  if (!React.isValidElement(child)) {
    return { language: '', content: children };
  }
  const className = child.props?.className || '';
  const match = /language-([^\s]+)/.exec(className);
  return {
    language: match ? match[1] : '',
    content: child.props?.children ?? children,
  };
};

const markdownComponents = {
  pre({ children }) {
    const { language, content } = extractCodeMeta(children);
    return (
      <div className="code-block-wrapper">
        <div className="code-header">
          <Code size={14} />
          <span>Suggested Fix</span>
          {language && <span className="code-lang">{language}</span>}
        </div>
        <pre className="code-block">
          <code>{content}</code>
        </pre>
      </div>
    );
  },
  code({ className, children, ...props }) {
    return (
      <code className={className ? className : 'inline-code'} {...props}>
        {children}
      </code>
    );
  },
};

const ChatInterface = () => {
  const [messages, setMessages] = useState([
    {
      role: 'agent',
      type: 'greeting',
      content: 'Hello! I am Aegis-8645, your local DevOps analyzer. Paste an error log or stack trace below, and I will analyze the root cause and suggest a fix.'
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userQuery = inputValue.trim();
    setInputValue('');
    setMessages(prev => [...prev, { role: 'user', content: userQuery }]);
    setIsLoading(true);

    try {
      const result = await askAgent(userQuery);

      if (!result || result.status === 'error' || typeof result.response !== 'string') {
        const errMsg = result?.message || 'The backend returned an error or empty response.';
        setMessages(prev => [...prev, {
          role: 'agent',
          type: 'error',
          content: errMsg,
        }]);
        return;
      }

      setMessages(prev => [...prev, {
        role: 'agent',
        type: 'analysis',
        content: result.response,
        metrics: result.npu_metrics || null,
        metadata: result.metadata || null,
        provider: result.provider || result.metadata?.provider || null,
        modelName: result.model_name || result.metadata?.model_name || null,
        tokensPerSec: result.tokens_per_sec ?? result.npu_metrics?.tokens_per_sec ?? null,
        ttftMs: result.ttft_ms ?? result.npu_metrics?.ttft_ms ?? null,
        simulated: Boolean(result.simulated ?? result.metadata?.simulated),
      }]);
    } catch (error) {
      const detail = error?.response?.data?.detail || error?.response?.data?.message;
      setMessages(prev => [...prev, {
        role: 'agent',
        type: 'error',
        content: detail || 'Error communicating with the backend. Please ensure the API server is running.',
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const renderMessageContent = (msg) => {
    if (msg.role === 'user') {
      return <div className="msg-text log-format">{msg.content}</div>;
    }

    if (msg.type === 'error') {
      return (
        <div className="msg-error">
          <AlertTriangle size={16} />
          {msg.content}
        </div>
      );
    }

    const safeContent = typeof msg.content === 'string' ? msg.content : '';
    const latencyMs = msg.metrics?.inference_latency_ms;
    const providerLabel = msg.provider || (msg.simulated ? 'mock' : 'unknown');
    const modelLabel = msg.modelName || 'unspecified';
    const hasTps = typeof msg.tokensPerSec === 'number';
    const hasTtft = typeof msg.ttftMs === 'number';

    return (
      <div className="msg-content-wrapper">
        <div className="msg-markdown">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={markdownComponents}
          >
            {safeContent}
          </ReactMarkdown>
        </div>

        {msg.metrics && (
          <div className="inference-metrics">
            <span className="metric-tag">
              {msg.simulated ? 'SIMULATED · ' : ''}{providerLabel}: {modelLabel}
            </span>
            {hasTps && (
              <span className="metric-tag">{msg.tokensPerSec.toFixed(1)} tok/s</span>
            )}
            {hasTtft && (
              <span className="metric-tag">TTFT: {msg.ttftMs.toFixed(0)}ms</span>
            )}
            {typeof latencyMs === 'number' && (
              <span className="metric-tag">Latency: {latencyMs.toFixed(0)}ms</span>
            )}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="chat-container">
      <div className="chat-messages">
        {messages.map((msg, idx) => (
          <div key={idx} className={`message-row ${msg.role === 'user' ? 'user-row' : 'agent-row'}`}>
            <div className={`message-avatar ${msg.role}`}>
              {msg.role === 'user' ? <User size={20} /> : <Bot size={20} />}
            </div>
            <div className="message-bubble">
              {renderMessageContent(msg)}
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="message-row agent-row">
            <div className="message-avatar agent">
              <Bot size={20} />
            </div>
            <div className="message-bubble loading-bubble">
              <Loader2 className="spinner" size={20} />
              <div className="loading-text">
                <span>Analyzing log</span>
                <span className="dots">...</span>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-area">
        <form onSubmit={handleSubmit} className="chat-form">
          <textarea
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder="Paste application logs or error stack trace here..."
            className="chat-textarea"
            rows="3"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSubmit(e);
              }
            }}
          />
          <button
            type="submit"
            className="btn btn-primary submit-btn"
            disabled={!inputValue.trim() || isLoading}
          >
            <Send size={18} />
          </button>
        </form>
      </div>
    </div>
  );
};

export default ChatInterface;
