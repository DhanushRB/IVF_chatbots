import React, { useState, useRef, useEffect } from 'react';
import { Send, Loader, Bot, User, Lightbulb, Sparkles } from 'lucide-react';
import { sendQuery } from '../services/api';

const ChatInterface = ({ sessionId, fileId, suggestions = [] }) => {
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const [context, setContext] = useState([]);
    const messagesEndRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    // Add welcome message on mount if empty
    useEffect(() => {
        if (messages.length === 0) {
            setMessages([{
                role: 'assistant',
                content: "Hello! I'm your IVF Data Assistant. I can help you analyze your datasets, find patterns, and answer specific questions about your data.\n\nWhat would you like to know?",
                intent: 'welcome',
                confidence: 1.0,
                suggestions: suggestions.length > 0 ? suggestions : []
            }]);
        }
    }, [fileId]);

    const handleSend = async (queryText = null) => {
        const query = queryText || input.trim();
        if (!query || loading) return;

        const userMessage = { role: 'user', content: query };
        setMessages((prev) => [...prev, userMessage]);
        setInput('');
        setLoading(true);

        try {
            const response = await sendQuery(sessionId, fileId, query, context);

            const botMessage = {
                role: 'assistant',
                content: response.answer,
                intent: response.intent,
                confidence: response.confidence,
                executionTime: response.execution_time_ms,
                pandasCode: response.pandas_code,
                suggestions: response.suggestions || [],
            };

            setMessages((prev) => [...prev, botMessage]);

            setContext((prev) => [
                ...prev,
                { role: 'user', content: query },
                { role: 'assistant', content: response.answer },
            ]);
        } catch (error) {
            const detail = error.response?.data?.detail;
            const content = typeof detail === 'object' ? detail.message : (detail || 'An error occurred. Please try again.');

            const errorMessage = {
                role: 'error',
                content: content,
            };
            setMessages((prev) => [...prev, errorMessage]);
        } finally {
            setLoading(false);
        }
    };

    const handleKeyPress = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const handleSuggestionClick = (suggestion) => {
        handleSend(suggestion);
    };

    return (
        <div className="flex flex-col h-full">
            {/* Messages Container */}
            <div className="flex-1 overflow-y-auto p-6 space-y-6">
                {messages.length === 0 && (
                    <div className="text-center mt-20 animate-fade-in">
                        <div className="relative inline-block mb-6">
                            <Bot className="w-24 h-24 text-indigo-600" />
                            <div className="absolute inset-0 bg-indigo-400 opacity-20 blur-2xl animate-pulse"></div>
                        </div>
                        <h3 className="text-2xl font-bold text-gray-800 mb-3">Ask me anything about your data!</h3>
                        <p className="text-gray-600">I'll analyze your CSV and provide accurate insights using AI.</p>
                    </div>
                )}

                {messages.map((message, index) => (
                    <div
                        key={index}
                        className={`flex gap-3 animate-slide-up ${message.role === 'user' ? 'justify-end' : 'justify-start'
                            }`}
                    >
                        {(message.role === 'assistant' || message.role === 'bot') && (
                            <div className="flex-shrink-0 mt-1">
                                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-md">
                                    <Bot className="w-5 h-5 text-white" />
                                </div>
                            </div>
                        )}

                        <div
                            className={`max-w-[85%] rounded-2xl px-5 py-4 shadow-sm border ${message.role === 'user'
                                ? 'bg-indigo-600 border-indigo-700 text-white shadow-indigo-100'
                                : message.role === 'error'
                                    ? 'bg-red-50 border-red-100 text-red-700'
                                    : 'bg-white border-gray-100 text-gray-800'
                                }`}
                        >
                            <p className="text-[15px] whitespace-pre-wrap leading-relaxed font-medium">{message.content}</p>

                            {(message.role === 'assistant' || message.role === 'bot') && message.intent !== 'welcome' && (
                                <div className="mt-4 pt-4 border-t border-gray-100 space-y-4">
                                    <div className="flex flex-wrap items-center gap-3 text-[11px] font-bold uppercase tracking-wider text-gray-400">
                                        <div className="flex items-center gap-1.5 bg-gray-50 px-2.5 py-1 rounded-md border border-gray-100">
                                            <Sparkles className="w-3 h-3 text-indigo-500" />
                                            <span className="text-gray-500">{message.intent}</span>
                                        </div>
                                        <div className="flex items-center gap-1.5 bg-gray-50 px-2.5 py-1 rounded-md border border-gray-100">
                                            <div className="w-1.5 h-1.5 rounded-full bg-green-500"></div>
                                            <span className="text-gray-500">{(message.confidence * 100).toFixed(0)}% Match</span>
                                        </div>
                                        <div className="flex items-center gap-1.5 bg-gray-50 px-2.5 py-1 rounded-md border border-gray-100">
                                            <span className="text-gray-500">{message.executionTime}ms</span>
                                        </div>
                                    </div>

                                    {message.suggestions && message.suggestions.length > 0 && (
                                        <div className="space-y-2">
                                            <p className="text-[11px] font-bold text-gray-400 uppercase tracking-widest flex items-center gap-1.5">
                                                <Lightbulb className="w-3.5 h-3.5 text-yellow-500" />
                                                Suggested
                                            </p>
                                            <div className="flex flex-wrap gap-2">
                                                {message.suggestions.map((suggestion, idx) => (
                                                    <button
                                                        key={idx}
                                                        onClick={() => handleSuggestionClick(suggestion)}
                                                        className="text-xs bg-white border border-gray-200 rounded-lg px-3.5 py-2 hover:border-indigo-400 hover:text-indigo-600 hover:bg-indigo-50/30 transition-all font-semibold text-gray-600 shadow-sm"
                                                    >
                                                        {suggestion}
                                                    </button>
                                                ))}
                                            </div>
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>

                        {message.role === 'user' && (
                            <div className="flex-shrink-0 mt-1">
                                <div className="w-8 h-8 rounded-lg bg-gray-800 flex items-center justify-center shadow-md">
                                    <User className="w-5 h-5 text-white" />
                                </div>
                            </div>
                        )}
                    </div>
                ))}

                {loading && (
                    <div className="flex gap-4 justify-start animate-slide-up">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg">
                            <Bot className="w-6 h-6 text-white" />
                        </div>
                        <div className="bg-white border-2 border-gray-100 rounded-2xl p-5 shadow-lg">
                            <Loader className="w-6 h-6 animate-spin text-indigo-600" />
                        </div>
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            {/* Initial Suggestions */}
            {messages.length === 0 && suggestions.length > 0 && (
                <div className="px-6 pb-6 animate-fade-in">
                    <p className="text-sm text-gray-600 mb-3 flex items-center gap-2 font-medium">
                        <Lightbulb className="w-4 h-4 text-yellow-500" />
                        Suggested questions to get started:
                    </p>
                    <div className="flex flex-wrap gap-3">
                        {suggestions.map((suggestion, idx) => (
                            <button
                                key={idx}
                                onClick={() => handleSuggestionClick(suggestion)}
                                className="text-sm bg-gradient-to-r from-indigo-50 to-purple-50 border-2 border-indigo-200 rounded-xl px-5 py-3 hover:from-indigo-100 hover:to-purple-100 hover:shadow-lg hover:scale-105 transition-all duration-200 font-medium text-indigo-700"
                            >
                                {suggestion}
                            </button>
                        ))}
                    </div>
                </div>
            )}

            {/* Input Area */}
            <div className="border-t border-gray-100 bg-white/90 backdrop-blur-md p-5">
                <div className="flex gap-3 max-w-5xl mx-auto">
                    <div className="flex-1 relative group">
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyPress={handleKeyPress}
                            placeholder="Ask a question about your data..."
                            className="w-full border border-gray-200 rounded-xl px-5 py-4 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/5 transition-all duration-300 text-[15px] text-gray-800 placeholder-gray-400 bg-gray-50/30 hover:bg-white"
                            disabled={loading}
                        />
                        <div className="absolute inset-0 rounded-xl shadow-inner pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity"></div>
                    </div>
                    <button
                        onClick={() => handleSend()}
                        disabled={!input.trim() || loading}
                        className="bg-gradient-to-r from-indigo-600 to-indigo-700 text-white rounded-xl px-8 py-4 hover:shadow-lg hover:shadow-indigo-200 hover:translate-y-[-1px] active:translate-y-[0px] disabled:opacity-40 disabled:cursor-not-allowed transition-all duration-200 flex items-center gap-2 font-bold shadow-md"
                    >
                        <Send className="w-5 h-5" />
                        <span className="hidden sm:inline">ANALYZE</span>
                    </button>
                </div>
            </div>
        </div>
    );
};

export default ChatInterface;
