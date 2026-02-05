import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Loader2, Sparkles, BarChart3, PieChart, LineChart, Copy, Check, Plus } from 'lucide-react';
import DOMPurify from 'dompurify';

interface Message {
  role: 'human' | 'ai';
  content: string;
}

// Funzione per renderizzare il contenuto del messaggio (gestione base per immagini/grafici)
const renderContent = (content: string) => {
  // Funzione per processare l'HTML e correggere i percorsi delle immagini
  const processHtml = (html: string) => {
    // Sostituisci i percorsi relativi delle immagini con percorsi assoluti
    // Cerca src="/charts/..." e aggiungi l'URL del backend
    let processed = html.replace(/src="\/charts\//g, 'src="http://127.0.0.1:5000/charts/');

    // Sostituisci i percorsi relativi dei PDF con percorsi assoluti
    // Cerca href="/downloads/reports/..." e aggiungi l'URL del backend
    processed = processed.replace(/href="\/downloads\/reports\//g, 'href="http://127.0.0.1:5000/downloads/reports/');

    // Retrocompatibilità per vecchi link (opzionale, ma utile)
    processed = processed.replace(/href="\/static\/reports\//g, 'href="http://127.0.0.1:5000/downloads/reports/');

    // Sanitizza l'HTML per sicurezza
    return DOMPurify.sanitize(processed, {
      ADD_TAGS: ['img', 'table', 'thead', 'tbody', 'tr', 'th', 'td', 'ul', 'li', 'b', 'strong', 'i', 'em', 'br', 'p', 'div', 'span', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'a'],
      ADD_ATTR: ['src', 'alt', 'class', 'border', 'style', 'href', 'target', 'download', 'onmouseover', 'onmouseout']
    });
  };

  return (
    <div
      className="prose prose-sm max-w-none dark:prose-invert overflow-x-auto"
      dangerouslySetInnerHTML={{ __html: processHtml(content) }}
    />
  );
};

const MessageBubble = ({ msg }: { msg: Message }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      const div = document.createElement('div');
      div.innerHTML = msg.content;

      // Cerca se c'è un'immagine nel contenuto
      const img = div.querySelector('img');

      if (img) {
        // Se c'è un'immagine, prova a copiarla come blob
        try {
          // Costruisci l'URL completo se è relativo
          let imgSrc = img.src;
          if (imgSrc.startsWith('/')) {
             imgSrc = `http://127.0.0.1:5000${imgSrc}`;
          }

          const response = await fetch(imgSrc);
          const blob = await response.blob();

          await navigator.clipboard.write([
            new ClipboardItem({
              [blob.type]: blob
            })
          ]);
        } catch (imgErr) {
          console.error('Failed to copy image, falling back to text:', imgErr);
          // Fallback al testo se la copia dell'immagine fallisce
          const text = div.textContent || div.innerText || '';
          await navigator.clipboard.writeText(text);
        }
      } else {
        // Se non c'è immagine, copia solo il testo
        const text = div.textContent || div.innerText || '';
        await navigator.clipboard.writeText(text);
      }

      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  return (
    <div className={`flex gap-4 ${msg.role === 'human' ? 'flex-row-reverse' : ''}`}>
      <div
        className={`w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0 shadow-sm ${
          msg.role === 'human'
            ? 'bg-gray-900'
            : 'bg-gradient-to-br from-purple-500 to-pink-500'
        }`}
      >
        {msg.role === 'human' ? (
          <User className="w-5 h-5 text-white" />
        ) : (
          <Bot className="w-6 h-6 text-white" />
        )}
      </div>

      <div className={`flex flex-col max-w-[85%] ${msg.role === 'human' ? 'items-end' : 'items-start'}`}>
        <div
          className={`rounded-2xl px-6 py-4 shadow-sm ${
            msg.role === 'human'
              ? 'bg-gray-900 text-white rounded-tr-none'
              : 'bg-gray-50 text-gray-800 border border-gray-100 rounded-tl-none'
          }`}
        >
          {renderContent(msg.content)}
        </div>
        {msg.role === 'ai' && (
          <button
            onClick={handleCopy}
            className="mt-2 flex items-center gap-1.5 text-xs text-gray-400 hover:text-purple-600 transition-colors px-2 py-1 rounded-md hover:bg-purple-50"
          >
            {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
            <span className="font-medium">{copied ? 'Copiato!' : 'Copia'}</span>
          </button>
        )}
      </div>
    </div>
  );
};

// Funzione per generare un session_id univoco
const generateSessionId = () => {
  return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
};

function App() {
  const [sessionId, setSessionId] = useState<string>(() => generateSessionId());
  const [messages, setMessages] = useState<Message[]>([
    { role: 'ai', content: 'Ciao! Sono il tuo assistente BI intelligente. Posso aiutarti ad analizzare dati, generare report e fornire insights approfonditi. Come posso supportarti oggi?' }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const sendMessage = async (text: string) => {
    if (!text.trim() || isLoading) return;

    const userMessage = text.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'human', content: userMessage }]);
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:5000/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: userMessage,
          session_id: sessionId
        }),
      });

      if (!response.ok) {
        throw new Error('Network response was not ok');
      }

      const data = await response.json();
      setMessages(prev => [...prev, { role: 'ai', content: data.response }]);
    } catch (error) {
      console.error('Error:', error);
      setMessages(prev => [...prev, { role: 'ai', content: 'Mi dispiace, si è verificato un errore. Riprova più tardi.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(input);
  };

  const handleNewChat = () => {
    // Genera un nuovo session_id
    const newSessionId = generateSessionId();
    setSessionId(newSessionId);

    // Reset dei messaggi
    setMessages([
      { role: 'ai', content: 'Ciao! Sono il tuo assistente BI intelligente. Posso aiutarti ad analizzare dati, generare report e fornire insights approfonditi. Come posso supportarti oggi?' }
    ]);

    // Reset dell'input
    setInput('');

    console.log('Nuova chat creata con session_id:', newSessionId);
  };

  const suggestions = [
    { icon: BarChart3, text: "Fatturato Q4 2025", color: "text-blue-600", bg: "bg-blue-100" },
    { icon: LineChart, text: "Andamento fatturato 2025 (grafico a linee)", color: "text-purple-600", bg: "bg-purple-100" },
    { icon: PieChart, text: "Distribuzione clienti per Fatturato 2025", color: "text-orange-600", bg: "bg-orange-100" },
  ];

  const hasStarted = messages.length > 1;

  return (
    <div className="flex flex-col h-screen bg-white">
      {/* Header */}
      <header className="bg-white border-b border-gray-100 px-4 md:px-8 py-4 flex items-center justify-between sticky top-0 z-10">
        <div className="flex items-center gap-3">
          <div className="bg-gradient-to-br from-purple-500 to-pink-500 p-2 rounded-xl shadow-lg shadow-purple-500/20">
            <Sparkles className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-gray-900">Assistente BI</h1>
            <p className="text-xs text-gray-500 font-medium">Powered by Momentum Digital</p>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <button
            onClick={handleNewChat}
            className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 text-white font-medium rounded-xl shadow-md hover:shadow-lg transition-all duration-200"
            title="Inizia una nuova chat"
          >
            <Plus className="w-5 h-5" />
            <span className="hidden sm:inline">Nuova Chat</span>
          </button>
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
            <span className="text-sm text-gray-500 font-medium hidden md:inline">Denti Lorenzo</span>
          </div>
        </div>
      </header>

      {/* Chat Area */}
      <main className="flex-1 overflow-y-auto p-4 md:p-8">
        <div className="max-w-4xl mx-auto space-y-8">
          {messages.map((msg, index) => (
            <MessageBubble key={index} msg={msg} />
          ))}

          {isLoading && (
            <div className="flex gap-4">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center flex-shrink-0 shadow-sm">
                <Bot className="w-6 h-6 text-white" />
              </div>
              <div className="bg-gray-50 border border-gray-100 rounded-2xl rounded-tl-none px-6 py-4 shadow-sm flex items-center gap-3">
                <Loader2 className="w-5 h-5 animate-spin text-purple-500" />
                <span className="text-gray-500 text-sm font-medium">Sto elaborando...</span>
              </div>
            </div>
          )}

          {/* Suggestions Cards - Only visible when chat hasn't started */}
          {!hasStarted && !isLoading && (
            <div className="mt-12 animate-fade-in">
              <p className="text-gray-500 text-sm font-medium mb-4 ml-1">Prova con questi esempi:</p>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {suggestions.map((s, i) => (
                  <button
                    key={i}
                    onClick={() => sendMessage(s.text)}
                    className="flex items-center gap-4 p-4 bg-white border border-gray-200 rounded-2xl hover:border-purple-300 hover:shadow-md transition-all text-left group"
                  >
                    <div className={`p-3 rounded-xl ${s.bg} group-hover:scale-110 transition-transform duration-300`}>
                      <s.icon className={`w-6 h-6 ${s.color}`} />
                    </div>
                    <span className="font-medium text-gray-700 group-hover:text-gray-900">{s.text}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          <div ref={messagesEndRef} className="h-32 md:h-48 flex-shrink-0" />
        </div>
      </main>

      {/* Input Area */}
      <footer className="fixed bottom-0 w-full bg-white/80 backdrop-blur-md border-t border-gray-100 p-4 md:p-6 z-20">
        <div className="max-w-4xl mx-auto relative">
          <form onSubmit={handleSubmit} className="relative flex gap-2 shadow-lg rounded-2xl bg-white border border-gray-200 focus-within:ring-2 focus-within:ring-purple-100 focus-within:border-purple-300 transition-all">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Scrivi un messaggio..."
              className="flex-1 bg-transparent text-gray-900 placeholder-gray-400 border-0 rounded-2xl px-4 py-3 md:px-6 md:py-4 focus:ring-0 outline-none"
              disabled={isLoading}
            />
            <button
              type="submit"
              disabled={!input.trim() || isLoading}
              className="absolute right-2 top-1.5 md:top-2 p-2 bg-gray-100 hover:bg-purple-500 hover:text-white disabled:opacity-50 disabled:hover:bg-gray-100 disabled:hover:text-gray-400 text-gray-400 rounded-xl transition-all duration-200"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
          <div className="text-center mt-3 flex items-center justify-center gap-2 text-xs text-gray-400 font-medium">
            <span>Premi Invio per inviare • L'AI può commettere errori</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
