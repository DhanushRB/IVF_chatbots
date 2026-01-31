import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api';

const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Session APIs
export const createSession = async () => {
    const response = await api.post('/session/', {});
    return response.data;
};

export const getSession = async (sessionId) => {
    const response = await api.get(`/session/${sessionId}`);
    return response.data;
};

export const deleteSession = async (sessionId) => {
    const response = await api.delete(`/session/${sessionId}`);
    return response.data;
};

// File Upload APIs
export const uploadFile = async (file, sessionId) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('session_id', sessionId);

    const response = await api.post('/upload/', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    });
    return response.data;
};

export const deleteFile = async (fileId) => {
    const response = await api.delete(`/upload/${fileId}`);
    return response.data;
};

// Chat APIs
export const sendQuery = async (sessionId, fileId, query, context = []) => {
    const response = await api.post('/chat/', {
        session_id: sessionId,
        file_id: fileId,
        query: query,
        context: context,
    });
    return response.data;
};

export const getQuerySuggestions = async (fileId) => {
    const response = await api.get(`/chat/suggestions/${fileId}`);
    return response.data;
};

// History APIs
export const getQueryHistory = async (sessionId, limit = 50) => {
    const response = await api.get(`/history/${sessionId}`, {
        params: { limit },
    });
    return response.data;
};

export const submitFeedback = async (queryId, rating, comment = null) => {
    const response = await api.post('/history/feedback', {
        query_id: queryId,
        rating: rating,
        comment: comment,
    });
    return response.data;
};

export default api;
