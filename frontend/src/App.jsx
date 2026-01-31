import React, { useState, useEffect } from 'react';
import FileUpload from './components/FileUpload';
import ChatInterface from './components/ChatInterface';
import CSVPreview from './components/CSVPreview';
import ResourceSidebar from './components/ResourceSidebar';
import { createSession, getSession, getQuerySuggestions } from './services/api';
import { Database, MessageSquare, FileSpreadsheet, Sparkles, BarChart3, Loader, Trash2, Plus, LogOut, FolderOpen } from 'lucide-react';

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [files, setFiles] = useState([]);
  const [activeFile, setActiveFile] = useState(null);
  const [suggestions, setSuggestions] = useState([]);
  const [activeTab, setActiveTab] = useState('upload');
  const [loading, setLoading] = useState(true);
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  useEffect(() => {
    const initSession = async () => {
      try {
        const savedSessionId = localStorage.getItem('ivf_session_id');
        let session;

        if (savedSessionId) {
          try {
            session = await getSession(savedSessionId);
            if (!session.is_active) {
              session = await createSession();
            }
          } catch (e) {
            session = await createSession();
          }
        } else {
          session = await createSession();
        }

        setSessionId(session.session_id);
        localStorage.setItem('ivf_session_id', session.session_id);

        if (session.files && session.files.length > 0) {
          setFiles(session.files);
          const lastFile = session.files[session.files.length - 1];
          setActiveFile(lastFile);
          setActiveTab('preview');
          fetchSuggestions(lastFile.file_id);
        }
      } catch (error) {
        console.error('Failed to initialize session:', error);
      } finally {
        setLoading(false);
      }
    };

    initSession();
  }, []);

  const fetchSuggestions = async (fileId) => {
    try {
      const suggestionsData = await getQuerySuggestions(fileId);
      setSuggestions(suggestionsData.suggestions);
    } catch (error) {
      console.error('Failed to fetch suggestions:', error);
    }
  };

  const handleFileUploaded = async (data) => {
    setFiles(prev => [...prev, data]);
    setActiveFile(data);
    setActiveTab('preview');
    fetchSuggestions(data.file_id);
  };

  const handleFileDelete = async (fileId) => {
    try {
      if (window.confirm('Are you sure you want to delete this file?')) {
        const { deleteFile } = await import('./services/api');
        await deleteFile(fileId);

        const updatedFiles = files.filter(f => f.file_id !== fileId);
        setFiles(updatedFiles);

        if (activeFile?.file_id === fileId) {
          if (updatedFiles.length > 0) {
            const nextFile = updatedFiles[updatedFiles.length - 1];
            setActiveFile(nextFile);
            fetchSuggestions(nextFile.file_id);
          } else {
            setActiveFile(null);
            setSuggestions([]);
            setActiveTab('upload');
          }
        }
      }
    } catch (error) {
      console.error('Failed to delete file:', error);
      alert('Failed to delete file');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 flex items-center justify-center">
        <div className="text-center">
          <div className="relative">
            <Database className="w-20 h-20 text-indigo-600 animate-pulse mx-auto mb-6" />
            <div className="absolute inset-0 bg-indigo-400 opacity-20 blur-2xl animate-pulse"></div>
          </div>
          <p className="text-xl font-semibold text-gray-700">Initializing IVF Chatbot...</p>
          <p className="text-sm text-gray-500 mt-2">Powered by Gemini AI</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 flex overflow-hidden h-screen">
      {/* Sidebar for Resources */}
      {isSidebarOpen && (
        <div className="fixed inset-0 z-[60] flex justify-end">
          <div className="absolute inset-0 bg-gray-900/20 backdrop-blur-sm" onClick={() => setIsSidebarOpen(false)} />
          <ResourceSidebar
            files={files}
            activeFile={activeFile}
            onFileSelect={(file) => {
              setActiveFile(file);
              setActiveTab('preview');
              fetchSuggestions(file.file_id);
              setIsSidebarOpen(false);
            }}
            onFileDelete={handleFileDelete}
            onAddNew={() => {
              setActiveTab('upload');
              setIsSidebarOpen(false);
            }}
            onClose={() => setIsSidebarOpen(false)}
          />
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Header with glassmorphism */}
        <header className="flex-shrink-0 z-50 backdrop-blur-md bg-white/80 border-b border-gray-200/60 shadow-sm px-6 py-4">
          <div className="max-w-7xl mx-auto flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="relative">
                <div className="absolute inset-0 bg-indigo-500/20 rounded-xl blur-lg animate-pulse"></div>
                <div className="relative bg-gradient-to-br from-indigo-600 to-purple-600 p-2.5 rounded-xl shadow-indigo-200/50 shadow-lg cursor-pointer" onClick={() => setActiveTab('upload')}>
                  <Sparkles className="w-6 h-6 text-white" />
                </div>
              </div>
              <div className="flex flex-col">
                <h1 className="text-2xl font-bold tracking-tight bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent">
                  IVF Chatbot
                </h1>
                <p className="text-[11px] font-bold text-indigo-500/80 uppercase tracking-widest leading-none mt-1">AI-Powered Data Analysis</p>
              </div>
            </div>

            <div className="flex items-center gap-4">
              {files.length > 0 && (
                <button
                  onClick={() => setIsSidebarOpen(true)}
                  className="flex items-center gap-2.5 bg-white border border-gray-200 px-4 py-2.5 rounded-xl font-bold text-xs text-gray-700 hover:border-indigo-200 hover:bg-indigo-50/50 transition-all shadow-sm"
                >
                  <Database className="w-4 h-4 text-indigo-600" />
                  RESOURCES
                  <span className="bg-indigo-100 text-indigo-600 px-1.5 py-0.5 rounded text-[10px]">{files.length}</span>
                </button>
              )}

              <button
                onClick={() => setActiveTab('upload')}
                className="bg-gradient-to-br from-indigo-600 to-purple-600 p-2.5 rounded-xl text-white shadow-lg shadow-indigo-200 hover:scale-105 transition-transform"
                title="Upload New File"
              >
                <Plus className="w-5 h-5" />
              </button>
            </div>
          </div>
        </header>

        {/* Navigation Tabs (Sub-header) */}
        {activeFile && (
          <div className="flex-shrink-0 z-40 backdrop-blur-md bg-white/70 border-b border-gray-200/50">
            <div className="max-w-7xl mx-auto px-6">
              <div className="flex justify-center gap-1">
                <button
                  onClick={() => setActiveTab('preview')}
                  className={`relative py-4 px-6 font-bold text-[13px] transition-all duration-200 ${activeTab === 'preview'
                    ? 'text-indigo-600 bg-indigo-50/50'
                    : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50/30'
                    }`}
                >
                  <div className="flex items-center gap-2">
                    <BarChart3 className="w-4 h-4" />
                    DATA PREVIEW
                  </div>
                  {activeTab === 'preview' && (
                    <div className="absolute bottom-0 left-4 right-4 h-0.5 bg-gradient-to-r from-indigo-600 to-purple-600 rounded-full"></div>
                  )}
                </button>

                <button
                  onClick={() => setActiveTab('chat')}
                  className={`relative py-4 px-6 font-bold text-[13px] transition-all duration-200 ${activeTab === 'chat'
                    ? 'text-indigo-600 bg-indigo-50/50'
                    : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50/30'
                    }`}
                >
                  <div className="flex items-center gap-2">
                    <MessageSquare className="w-4 h-4" />
                    CHAT ANALYSIS
                  </div>
                  {activeTab === 'chat' && (
                    <div className="absolute bottom-0 left-4 right-4 h-0.5 bg-gradient-to-r from-indigo-600 to-purple-600 rounded-full"></div>
                  )}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Main Content Area */}
        <main className="flex-1 overflow-y-auto w-full">
          <div className="max-w-7xl mx-auto px-6 py-8">
            {(activeTab === 'upload' || !activeFile) ? (
              <div className="max-w-3xl mx-auto text-center space-y-8 py-8 animate-fade-in">
                <div className="space-y-3">
                  <h2 className="text-4xl font-extrabold tracking-tight text-gray-900">
                    {activeFile ? 'Add New Dataset' : 'Analyze Your IVF Data'}
                  </h2>
                  <p className="text-lg text-gray-600 font-medium">
                    Upload your CSV or Excel files to get started with AI-driven insights.
                  </p>
                </div>
                <FileUpload onFileUploaded={handleFileUploaded} sessionId={sessionId} />

                {files.length > 0 && (
                  <button
                    onClick={() => setIsSidebarOpen(true)}
                    className="text-indigo-600 font-bold text-sm flex items-center justify-center gap-2 mx-auto hover:gap-3 transition-all"
                  >
                    View existing resources <Plus className="w-4 h-4" />
                  </button>
                )}
              </div>
            ) : (
              <div className="h-full animate-fade-in">
                {activeTab === 'preview' && <CSVPreview fileData={activeFile} />}

                {activeTab === 'chat' && (
                  <div className="h-[calc(100vh-220px)] bg-white rounded-3xl shadow-xl shadow-indigo-100/50 border border-gray-100 overflow-hidden relative">
                    <div className="absolute top-4 right-4 z-10">
                      <button
                        onClick={() => setIsSidebarOpen(true)}
                        className="bg-white/80 backdrop-blur rounded-full p-2 border border-gray-200 shadow-sm text-gray-500 hover:text-indigo-600 hover:border-indigo-200 transition-all"
                        title="View Resources"
                      >
                        <FolderOpen className="w-5 h-5" />
                      </button>
                    </div>
                    <ChatInterface
                      sessionId={sessionId}
                      fileId={activeFile.file_id}
                      suggestions={suggestions}
                    />
                  </div>
                )}
              </div>
            )}
          </div>
        </main>

        <footer className="flex-shrink-0 bg-white/40 border-t border-gray-200/50 backdrop-blur-sm px-6 py-4">
          <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-[11px] font-bold text-gray-400 uppercase tracking-widest">
            <div className="flex items-center gap-2 px-3 py-1.5 bg-white/50 rounded-lg border border-gray-100">
              <Sparkles className="w-3.5 h-3.5 text-indigo-500" />
              <span>Gemini 2.0 Flash</span>
            </div>
            <div className="flex items-center gap-6">
              <span className="hover:text-indigo-500 transition-colors cursor-default">FastAPI Backend</span>
              <span className="hover:text-indigo-500 transition-colors cursor-default">React Frontend</span>
              <span className="hover:text-indigo-500 transition-colors cursor-default">Tailwind Styling</span>
            </div>
          </div>
        </footer>
      </div>
    </div>
  );
}

export default App;
