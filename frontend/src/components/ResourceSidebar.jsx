import React from 'react';
import { FileSpreadsheet, Trash2, Plus, X, FolderOpen, Database } from 'lucide-react';

function ResourceSidebar({ files, activeFile, onFileSelect, onFileDelete, onAddNew, onClose }) {
    return (
        <div className="flex flex-col h-full bg-white border-l border-gray-200 shadow-2xl animate-slide-in-right w-80">
            {/* Header */}
            <div className="p-6 border-b border-gray-100 flex items-center justify-between bg-gradient-to-r from-indigo-50/50 to-purple-50/50">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-indigo-600 flex items-center justify-center shadow-indigo-100 shadow-lg">
                        <Database className="w-5 h-5 text-white" />
                    </div>
                    <div>
                        <h3 className="font-bold text-gray-900 leading-tight">Resources</h3>
                        <p className="text-[11px] font-bold text-indigo-500 uppercase tracking-widest">{files.length} Dataset{files.length !== 1 ? 's' : ''}</p>
                    </div>
                </div>
                <button
                    onClick={onClose}
                    className="p-2 hover:bg-gray-100 rounded-lg transition-colors text-gray-400 hover:text-gray-600"
                >
                    <X className="w-5 h-5" />
                </button>
            </div>

            {/* File List */}
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
                {files.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-40 text-center space-y-3 p-6 border-2 border-dashed border-gray-100 rounded-2xl">
                        <FolderOpen className="w-10 h-10 text-gray-200" />
                        <p className="text-sm text-gray-400 font-medium">No resources found</p>
                    </div>
                ) : (
                    files.map((file) => (
                        <div
                            key={file.file_id}
                            onClick={() => onFileSelect(file)}
                            className={`group relative p-4 rounded-2xl border transition-all cursor-pointer ${activeFile?.file_id === file.file_id
                                    ? 'bg-indigo-50 border-indigo-200 shadow-sm'
                                    : 'bg-white border-gray-100 hover:border-indigo-100 hover:bg-gray-50/50'
                                }`}
                        >
                            <div className="flex items-start gap-3">
                                <div className={`w-10 h-10 rounded-xl flex items-center justify-center transition-colors ${activeFile?.file_id === file.file_id ? 'bg-indigo-600 text-white' : 'bg-gray-50 text-indigo-600 group-hover:bg-indigo-100'
                                    }`}>
                                    <FileSpreadsheet className="w-5 h-5" />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <p className={`text-sm font-bold truncate ${activeFile?.file_id === file.file_id ? 'text-indigo-900' : 'text-gray-900'
                                        }`}>
                                        {file.original_filename}
                                    </p>
                                    <p className="text-[11px] font-medium text-gray-500 mt-0.5">
                                        {file.row_count.toLocaleString()} rows • {file.column_count} cols
                                    </p>
                                </div>
                            </div>

                            <button
                                onClick={(e) => {
                                    e.stopPropagation();
                                    onFileDelete(file.file_id);
                                }}
                                className={`absolute top-3 right-3 p-2 rounded-lg transition-all opacity-0 group-hover:opacity-100 ${activeFile?.file_id === file.file_id
                                        ? 'hover:bg-indigo-100 text-indigo-400 hover:text-red-500'
                                        : 'hover:bg-gray-100 text-gray-300 hover:text-red-500'
                                    }`}
                                title="Delete file"
                            >
                                <Trash2 className="w-4 h-4" />
                            </button>
                        </div>
                    ))
                )}
            </div>

            {/* Footer Action */}
            <div className="p-6 border-t border-gray-100 bg-gray-50/30">
                <button
                    onClick={onAddNew}
                    className="w-full bg-white border border-gray-200 rounded-xl py-3 px-4 flex items-center justify-center gap-2 text-sm font-bold text-gray-700 hover:border-indigo-300 hover:text-indigo-600 hover:shadow-md transition-all active:scale-[0.98]"
                >
                    <Plus className="w-4 h-4" />
                    ADD NEW DATASET
                </button>
            </div>
        </div>
    );
}

export default ResourceSidebar;
