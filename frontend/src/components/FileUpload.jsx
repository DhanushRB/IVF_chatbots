import React, { useState, useCallback } from 'react';
import { Upload, File, CheckCircle, XCircle, Loader, Cloud } from 'lucide-react';

const FileUpload = ({ onFileUploaded, sessionId }) => {
    const [isDragging, setIsDragging] = useState(false);
    const [uploading, setUploading] = useState(false);
    const [error, setError] = useState(null);
    const [success, setSuccess] = useState(false);

    const handleDrag = useCallback((e) => {
        e.preventDefault();
        e.stopPropagation();
    }, []);

    const handleDragIn = useCallback((e) => {
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(true);
    }, []);

    const handleDragOut = useCallback((e) => {
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(false);
    }, []);

    const handleDrop = useCallback((e) => {
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(false);

        const files = e.dataTransfer.files;
        if (files && files.length > 0) {
            handleFile(files[0]);
        }
    }, []);

    const handleFileInput = (e) => {
        const files = e.target.files;
        if (files && files.length > 0) {
            handleFile(files[0]);
        }
    };

    const handleFile = async (file) => {
        // Validate file
        const allowedExtensions = ['.csv', '.xlsx', '.xls'];
        const fileExt = '.' + file.name.toLowerCase().split('.').pop();

        if (!allowedExtensions.includes(fileExt)) {
            setError(`Please upload a CSV or Excel file (${allowedExtensions.join(', ')})`);
            return;
        }

        if (file.size > 50 * 1024 * 1024) {
            setError('File size must be less than 50MB');
            return;
        }

        if (!sessionId) {
            setError('Session not initialized. Please refresh the page.');
            return;
        }

        setUploading(true);
        setError(null);
        setSuccess(false);

        try {
            const formData = new FormData();
            formData.append('file', file);
            formData.append('session_id', sessionId);

            const response = await fetch('http://localhost:8000/api/upload/', {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Upload failed');
            }

            const data = await response.json();
            setSuccess(true);
            setTimeout(() => {
                onFileUploaded(data);
            }, 800);
        } catch (err) {
            setError(err.message);
        } finally {
            setUploading(false);
        }
    };

    return (
        <div className="w-full max-w-3xl mx-auto p-8">
            <div
                className={`relative border-2 border-dashed rounded-3xl p-10 text-center transition-all duration-500 ${isDragging
                    ? 'border-indigo-500 bg-indigo-50/30 scale-[1.02]'
                    : 'border-gray-200 hover:border-indigo-300 hover:bg-gray-50/50 hover:shadow-xl hover:shadow-indigo-50'
                    } ${uploading ? 'opacity-70 pointer-events-none' : ''} ${success ? 'border-green-500 bg-green-50/30' : ''
                    } ${error ? 'border-red-400 bg-red-50/30' : ''}`}
                onDragEnter={handleDragIn}
                onDragLeave={handleDragOut}
                onDragOver={handleDrag}
                onDrop={handleDrop}
            >
                <input
                    type="file"
                    accept=".csv,.xlsx,.xls"
                    onChange={handleFileInput}
                    className="hidden"
                    id="file-upload"
                    disabled={uploading}
                />

                <label htmlFor="file-upload" className="cursor-pointer">
                    <div className="flex flex-col items-center gap-5">
                        {/* Icon with animation */}
                        <div className="relative">
                            {uploading ? (
                                <div className="relative">
                                    <Loader className="w-16 h-16 text-indigo-600 animate-spin" />
                                    <div className="absolute inset-0 bg-indigo-400/20 blur-xl animate-pulse"></div>
                                </div>
                            ) : success ? (
                                <div className="relative">
                                    <CheckCircle className="w-16 h-16 text-green-500 animate-bounce" />
                                    <div className="absolute inset-0 bg-green-400/20 blur-xl"></div>
                                </div>
                            ) : error ? (
                                <div className="relative">
                                    <XCircle className="w-16 h-16 text-red-500" />
                                    <div className="absolute inset-0 bg-red-400/20 blur-xl"></div>
                                </div>
                            ) : (
                                <div className="relative group">
                                    <div className="w-20 h-20 rounded-2xl bg-indigo-50 flex items-center justify-center group-hover:scale-110 group-hover:bg-indigo-100 transition-all duration-500 shadow-sm border border-indigo-100/50">
                                        <Cloud className="w-10 h-10 text-indigo-600" />
                                        <Upload className="w-5 h-5 text-indigo-700 absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 group-hover:translate-y-[-70%] transition-all duration-300" />
                                    </div>
                                    <div className="absolute inset-x-0 -bottom-2 h-4 bg-indigo-200/20 blur-xl opacity-0 group-hover:opacity-100 transition-opacity"></div>
                                </div>
                            )}
                        </div>

                        {/* Text */}
                        <div className="space-y-2">
                            <p className="text-xl font-bold text-gray-800">
                                {uploading
                                    ? 'Processing data...'
                                    : success
                                        ? 'Upload complete!'
                                        : error
                                            ? 'Something went wrong'
                                            : 'Drop your dataset here'}
                            </p>
                            <p className="text-sm font-medium text-gray-500">
                                {uploading
                                    ? 'Analyzing structure and patterns'
                                    : success
                                        ? 'Your file is ready for analysis'
                                        : error
                                            ? 'Please try a different file'
                                            : 'or click to browse your files (CSV/Excel)'}
                            </p>
                        </div>

                        {/* Features */}
                        {!uploading && !success && !error && (
                            <div className="grid grid-cols-3 gap-6 mt-4 text-sm text-gray-600">
                                <div className="flex flex-col items-center gap-2">
                                    <div className="w-12 h-12 rounded-full bg-indigo-100 flex items-center justify-center">
                                        <File className="w-6 h-6 text-indigo-600" />
                                    </div>
                                    <span className="font-medium">CSV / Excel</span>
                                </div>
                                <div className="flex flex-col items-center gap-2">
                                    <div className="w-12 h-12 rounded-full bg-purple-100 flex items-center justify-center">
                                        <Upload className="w-6 h-6 text-purple-600" />
                                    </div>
                                    <span className="font-medium">Up to 50MB</span>
                                </div>
                                <div className="flex flex-col items-center gap-2">
                                    <div className="w-12 h-12 rounded-full bg-pink-100 flex items-center justify-center">
                                        <CheckCircle className="w-6 h-6 text-pink-600" />
                                    </div>
                                    <span className="font-medium">Secure Upload</span>
                                </div>
                            </div>
                        )}
                    </div>
                </label>

                {/* Error message */}
                {error && (
                    <div className="mt-6 p-4 bg-red-100 border border-red-300 rounded-xl animate-shake">
                        <p className="text-red-700 font-medium">{error}</p>
                    </div>
                )}
            </div>
        </div>
    );
};

export default FileUpload;
