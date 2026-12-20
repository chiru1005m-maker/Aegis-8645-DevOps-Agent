import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  Activity,
  Send,
  Bot,
  User,
  Code,
  AlertTriangle,
  Loader2,
  Copy,
  Check,
  Trash2,
  Sparkles,
} from 'lucide-react';
import { askAgent } from '../services/api';
import './ChatInterface.css';

const GREETING_MESSAGE = {
  role: 'agent',
  type: 'greeting',
  content:
    'Hello! I am **Aegis-8645**, your local DevOps root-cause analyzer. Paste an error log, stack trace, or pick a starter prompt below to analyze the failure and get a unified-diff fix.',
};

const STARTER_PROMPTS = [
  'Analyze Pydantic ModuleNotFoundError in FastAPI startup',
  'Debug Docker container exit code 137 (OOMKilled)',
  'Explain CUDA Out of Memory during PyTorch inference',
];

const extractText = (node) => {
  if (typeof node === 'string' || typeof node === 'number') return String(node);
  if (Array.isArray(node)) return node.map(extractText).join('');
  if (React.isValidElement(node)) return extractText(node.props?.children);
  return '';
};

const extractCodeMeta = (children) => {
  const child = React.Children.toArray(children)[0];
  if (!React.isValidElement(child)) {
    return { language: '', rawText: extractText(children), content: children };
  }
  const className = child.props?.className || '';
  const match = /language-([^\s]+)/.exec(className);
  const rawText = extractText(child.props?.children);
  return {
    language: match ? match[1].toLowerCase() : '',
    rawText,
    content: child.props?.children ?? children,
  };
};

const getDiffLineClass = (line) => {
  if (line.startsWith('@@')) return 'diff-line diff-hunk';
  if (line.startsWith('+++') || line.startsWith('---')) return 'diff-line diff-meta';
  if (line.startsWith('+')) return 'diff-line diff-add';
  if (line.startsWith('-')) return 'diff-line diff-del';
  return 'diff-line diff-ctx';
};

const CodeBlock = ({ children }) => {
  const [copied, setCopied] = useState(false);
  const timerRef = useRef(null);
  const { language, rawText, content } = extractCodeMeta(children);
  const trimmedText = rawText.replace(/\n$/, '');
  const isDiff = language === 'diff' || language === 'patch';

  useEffect(() => {
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, []);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(trimmedText);
      setCopied(true);
      if (timerRef.current) clearTimeout(timerRef.current);
      timerRef.current = setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="code-block-wrapper">
      <div className="code-header">
        <div className="code-header-left">
          <Code size={14} />
          <span>Suggested Fix</span>
          {language && <span className="code-lang">{language}</span>}
        </div>
        <button
          type="button"
          className={`copy-btn ${copied ? 'copied' : ''}`}
          onClick={handleCopy}
          aria-label="Copy code block"
        >
          {copied ? <Check size={13} /> : <Copy size={13} />}
          <span>{copied ? 'Copied!' : 'Copy'}</span>
        </button>
      </div>
      <pre className={`code-block ${isDiff ? 'is-diff' : ''}`}>
        {isDiff ? (
          <code>
            {trimmedText.split('\n').map((line, i) => (
              <span key={i} className={getDiffLineClass(line)}>
                {line || ' '}
              </span>
            ))}
          </code>
        ) : (
          <code>{content}</code>
        )}
      </pre>
    </div>
  );
};

const markdownComponents = {
  pre({ children }) {
    return <CodeBlock>{children}</CodeBlock>;
  },
  code({ className, children, ...props }) {
    return (
      <code className={className ? className : 'inline-code'} {...props}>
        {children}
      </code>
    );
  },
};

const ChatInterface = ({ activeModel = 'local model' }) => {
  const [messages, setMessages] = useState([GREETING_MESSAGE]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const submitQuery = async (rawQuery) => {
    const userQuery = rawQuery.trim();
    if (!userQuery || isLoading) return;

    setInputValue('');
    setMessages((prev) => [...prev, { role: 'user', content: userQuery }]);
    setIsLoading(true);

    try {
      const result = await askAgent(userQuery);

      if (!result || result.status === 'error' || typeof result.response !== 'string') {
        const errMsg = result?.message || 'The backend returned an error or empty response.';
        setMessages((prev) => [
          ...prev,
          {
            role: 'agent',
            type: 'error',
            content: errMsg,
          },
        ]);
        return;
      }

      setMessages((prev) => [
        ...prev,
        {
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
        },
      ]);
    } catch (error) {
      const detail = error?.response?.data?.detail || error?.response?.data?.message;
      setMessages((prev) => [
        ...prev,
        {
          role: 'agent',
          type: 'error',
          content:
            detail || 'Error communicating with the backend. Please ensure the API server is running.',
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    submitQuery(inputValue);
  };

  const handleClearChat = () => {
    if (isLoading) return;
    setMessages([GREETING_MESSAGE]);
    setInputValue('');
  };

  const showStarterPrompts =
    messages.length === 1 && messages[0].type === 'greeting' && !isLoading;
  const canClear = messages.length > 1 && !isLoading;

  const renderMessageContent = (msg) => {
    if (msg.role === 'user') {
      return <div className="msg-text log-format">{msg.content}</div>;
    }

    if (msg.type === 'error') {
      return (
        <div className="msg-error">
          <AlertTriangle size={16} />
          <span>{msg.content}</span>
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
          <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
            {safeContent}
          </ReactMarkdown>
        </div>

        {showStarterPrompts && msg.type === 'greeting' && (
          <div className="starter-prompts">
            <span className="starter-label">
              <Sparkles size={13} /> Try a quick example:
            </span>
            <div className="starter-chips">
              {STARTER_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  className="starter-chip"
                  onClick={() => submitQuery(prompt)}
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        )}

        {msg.metrics && (
          <div className="inference-metrics">
            <span className={`metric-tag metric-provider ${msg.simulated ? 'metric-simulated' : ''}`}>
              {msg.simulated ? 'SIMULATED · ' : ''}
              {providerLabel}: {modelLabel}
            </span>
            {hasTps && (
              <span className="metric-tag tabular-nums">{msg.tokensPerSec.toFixed(1)} tok/s</span>
            )}
            {hasTtft && (
              <span className="metric-tag tabular-nums">TTFT: {msg.ttftMs.toFixed(0)}ms</span>
            )}
            {typeof latencyMs === 'number' && (
              <span className="metric-tag tabular-nums">Latency: {latencyMs.toFixed(0)}ms</span>
            )}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="chat-panel">
      <div className="section-header">
        <div className="section-title-group">
          <Activity size={19} className="text-accent" />
          <h2>Root Cause Analyzer</h2>
        </div>
        <button
          type="button"
          className="clear-chat-btn"
          onClick={handleClearChat}
          disabled={!canClear}
          title="Clear conversation"
        >
          <Trash2 size={14} />
          <span>Clear chat</span>
        </button>
      </div>

      <div className="chat-container">
        <div className="chat-messages">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`message-row ${msg.role === 'user' ? 'user-row' : 'agent-row'}`}
            >
              <div className={`message-avatar ${msg.role}`}>
                {msg.role === 'user' ? <User size={18} /> : <Bot size={18} />}
              </div>
              <div className="message-bubble">{renderMessageContent(msg)}</div>
            </div>
          ))}

          {isLoading && (
            <div className="message-row agent-row">
              <div className="message-avatar agent">
                <Bot size={18} />
              </div>
              <div className="message-bubble loading-bubble">
                <div className="loading-header">
                  <Loader2 className="spinner" size={16} />
                  <span>Analyzing logs on {activeModel}...</span>
                </div>
                <div className="skeleton-lines" aria-hidden="true">
                  <div className="skeleton-line w-85"></div>
                  <div className="skeleton-line w-65"></div>
                  <div className="skeleton-line w-45"></div>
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
              placeholder="Paste application logs or error stack trace here... (Enter to send, Shift+Enter for newline)"
              className="chat-textarea"
              rows="3"
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  submitQuery(inputValue);
                }
              }}
            />
            <button
              type="submit"
              className="btn btn-primary submit-btn"
              disabled={!inputValue.trim() || isLoading}
              aria-label="Send prompt"
            >
              <Send size={18} />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;
