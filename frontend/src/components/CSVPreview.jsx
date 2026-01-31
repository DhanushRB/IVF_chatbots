import React from 'react';
import { Table, FileText, TrendingUp, Database, Hash } from 'lucide-react';

const CSVPreview = ({ fileData }) => {
    if (!fileData || !fileData.preview) {
        return null;
    }

    const { original_filename, row_count, column_count, columns_schema, preview } = fileData;

    return (
        <div className="w-full p-6 space-y-6">
            {/* File Info Header with cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="bg-white rounded-2xl p-5 border border-gray-100 shadow-sm animate-slide-up bg-gradient-to-br from-white to-indigo-50/30">
                    <div className="flex items-center gap-3 mb-3">
                        <div className="w-10 h-10 rounded-xl bg-indigo-50 flex items-center justify-center">
                            <Database className="w-5 h-5 text-indigo-600" />
                        </div>
                        <p className="text-[11px] font-bold text-indigo-500 uppercase tracking-widest">Total Rows</p>
                    </div>
                    <p className="text-3xl font-extrabold text-gray-900 tracking-tight">{row_count.toLocaleString()}</p>
                </div>

                <div className="bg-white rounded-2xl p-5 border border-gray-100 shadow-sm animate-slide-up bg-gradient-to-br from-white to-purple-50/30" style={{ animationDelay: '0.1s' }}>
                    <div className="flex items-center gap-3 mb-3">
                        <div className="w-10 h-10 rounded-xl bg-purple-50 flex items-center justify-center">
                            <Table className="w-5 h-5 text-purple-600" />
                        </div>
                        <p className="text-[11px] font-bold text-purple-500 uppercase tracking-widest">Columns</p>
                    </div>
                    <p className="text-3xl font-extrabold text-gray-900 tracking-tight">{column_count}</p>
                </div>

                <div className="bg-white rounded-2xl p-5 border border-gray-100 shadow-sm animate-slide-up bg-gradient-to-br from-white to-pink-50/30" style={{ animationDelay: '0.2s' }}>
                    <div className="flex items-center gap-3 mb-3">
                        <div className="w-10 h-10 rounded-xl bg-pink-50 flex items-center justify-center">
                            <Hash className="w-5 h-5 text-pink-600" />
                        </div>
                        <p className="text-[11px] font-bold text-pink-500 uppercase tracking-widest">Numeric</p>
                    </div>
                    <p className="text-3xl font-extrabold text-gray-900 tracking-tight">
                        {columns_schema.numeric_columns?.length || 0}
                    </p>
                </div>

                <div className="bg-white rounded-2xl p-5 border border-gray-100 shadow-sm animate-slide-up bg-gradient-to-br from-white to-blue-50/30" style={{ animationDelay: '0.3s' }}>
                    <div className="flex items-center gap-3 mb-3">
                        <div className="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center">
                            <TrendingUp className="w-5 h-5 text-blue-600" />
                        </div>
                        <p className="text-[11px] font-bold text-blue-500 uppercase tracking-widest">Categorical</p>
                    </div>
                    <p className="text-3xl font-extrabold text-gray-900 tracking-tight">
                        {columns_schema.categorical_columns?.length || 0}
                    </p>
                </div>
            </div>

            {/* Column Information */}
            <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6 animate-fade-in">
                <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
                        <Table className="w-5 h-5 text-white" />
                    </div>
                    Column Details
                </h3>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {columns_schema.columns?.map((col, index) => (
                        <div
                            key={index}
                            className="group border-2 border-gray-200 rounded-xl p-5 hover:border-indigo-400 hover:shadow-lg transition-all duration-300 bg-gradient-to-br from-white to-gray-50"
                        >
                            <div className="flex items-center justify-between mb-3">
                                <h4 className="font-bold text-gray-800 truncate flex-1 group-hover:text-indigo-600 transition-colors">
                                    {col.name}
                                </h4>
                                <span className="text-xs font-semibold bg-indigo-100 text-indigo-700 px-3 py-1 rounded-full">
                                    {col.dtype}
                                </span>
                            </div>

                            <div className="space-y-2 text-sm text-gray-600">
                                <div className="flex items-center justify-between">
                                    <span>Unique values:</span>
                                    <span className="font-semibold text-gray-800">{col.unique_count.toLocaleString()}</span>
                                </div>
                                {col.nullable && (
                                    <div className="flex items-center gap-2 text-orange-600 bg-orange-50 px-2 py-1 rounded">
                                        <div className="w-2 h-2 rounded-full bg-orange-500"></div>
                                        <span className="text-xs font-medium">Contains nulls</span>
                                    </div>
                                )}
                                {col.sample_values && col.sample_values.length > 0 && (
                                    <div className="mt-3 pt-3 border-t border-gray-200">
                                        <p className="text-xs text-gray-500 mb-1">Sample values:</p>
                                        <p className="text-xs text-gray-700 font-medium truncate">
                                            {col.sample_values.slice(0, 3).join(', ')}
                                        </p>
                                    </div>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Data Preview Table */}
            <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6 animate-fade-in">
                <div className="flex items-center justify-between mb-6">
                    <h3 className="text-xl font-bold text-gray-800 flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
                            <FileText className="w-5 h-5 text-white" />
                        </div>
                        Data Preview
                        <span className="text-xs font-bold text-gray-400 uppercase tracking-widest bg-gray-50 px-2 py-1 rounded ml-2">Samples</span>
                    </h3>
                </div>

                <div className="overflow-x-auto rounded-xl border border-gray-100 shadow-inner bg-gray-50/20">
                    <table className="min-w-full divide-y divide-gray-200">
                        <thead>
                            <tr className="bg-gray-50/80">
                                {columns_schema.columns?.map((col, index) => (
                                    <th
                                        key={index}
                                        className="px-6 py-4 text-left text-[11px] font-bold text-gray-500 uppercase tracking-widest border-b border-gray-200"
                                    >
                                        {col.name}
                                    </th>
                                ))}
                            </tr>
                        </thead>
                        <tbody className="bg-white divide-y divide-gray-100">
                            {preview.map((row, rowIndex) => (
                                <tr
                                    key={rowIndex}
                                    className="hover:bg-indigo-50/40 transition-colors duration-100"
                                >
                                    {columns_schema.columns?.map((col, colIndex) => (
                                        <td
                                            key={colIndex}
                                            className="px-6 py-4 text-sm text-gray-600 whitespace-nowrap font-medium"
                                        >
                                            {row[col.name] !== null && row[col.name] !== undefined
                                                ? String(row[col.name])
                                                : <span className="text-gray-300 italic font-normal">null</span>}
                                        </td>
                                    ))}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
};

export default CSVPreview;
