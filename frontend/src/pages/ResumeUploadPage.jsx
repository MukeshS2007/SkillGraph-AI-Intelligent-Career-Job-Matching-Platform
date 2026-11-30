import React, { useState, useRef } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { resumesApi } from '../api/resumes';
import { getErrorMessage } from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Badge from '../components/common/Badge';
import Alert from '../components/common/Alert';
import {
  FileUp,
  FileCheck,
  AlertTriangle,
  ArrowRight,
  UploadCloud,
  CheckCircle2,
  FileText,
} from 'lucide-react';

export default function ResumeUploadPage() {
  const navigate = useNavigate();
  const fileInputRef = useRef(null);

  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [uploadResult, setUploadResult] = useState(null);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const validateAndSelectFile = (file) => {
    setErrorMessage('');
    setUploadResult(null);

    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.pdf') && file.type !== 'application/pdf') {
      setErrorMessage('Only PDF format resumes are accepted. Please provide a .pdf file.');
      return;
    }

    const maxSize = 5 * 1024 * 1024; // 5 MB
    if (file.size > maxSize) {
      setErrorMessage('File size exceeds the 5 MB limit. Please upload a smaller PDF resume.');
      return;
    }

    if (file.size === 0) {
      setErrorMessage('The selected file is empty (0 bytes). Please select a valid resume.');
      return;
    }

    setSelectedFile(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSelectFile(e.dataTransfer.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    setIsUploading(true);
    setErrorMessage('');

    try {
      const result = await resumesApi.uploadResume(selectedFile);
      setUploadResult(result);
    } catch (err) {
      setErrorMessage(getErrorMessage(err));
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Upload Candidate Resume
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Upload PDF resumes to extract structured technical skills using spaCy PhraseMatcher.
        </p>
      </div>

      {errorMessage && (
        <Alert type="error" onClose={() => setErrorMessage('')}>
          {errorMessage}
        </Alert>
      )}

      {/* Upload Zone Card */}
      {!uploadResult ? (
        <Card>
          <div
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all duration-200 ${
              dragActive
                ? 'border-brand-500 bg-brand-50/50 scale-[1.01]'
                : selectedFile
                ? 'border-emerald-400 bg-emerald-50/30'
                : 'border-slate-300 hover:border-slate-400 bg-slate-50/50'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => {
                if (e.target.files && e.target.files[0]) {
                  validateAndSelectFile(e.target.files[0]);
                }
              }}
            />

            <div className="w-14 h-14 rounded-2xl bg-white shadow-xs border border-slate-200/80 mx-auto flex items-center justify-center text-brand-600 mb-4">
              <UploadCloud className="w-7 h-7" />
            </div>

            {selectedFile ? (
              <div>
                <p className="text-sm font-semibold text-emerald-800">
                  {selectedFile.name}
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Ready for extraction • {Math.round(selectedFile.size / 1024)} KB
                </p>
                <span className="inline-block mt-3 text-xs text-brand-600 underline font-medium">
                  Click to select a different file
                </span>
              </div>
            ) : (
              <div>
                <p className="text-sm font-semibold text-slate-800">
                  Click to browse or drag and drop your PDF resume here
                </p>
                <p className="text-xs text-slate-500 mt-1.5">
                  PDF format only • Searchable text layer required • Maximum 5 MB
                </p>
              </div>
            )}
          </div>

          <div className="mt-6 flex justify-end gap-3">
            {selectedFile && (
              <Button
                variant="outline"
                size="md"
                onClick={() => {
                  setSelectedFile(null);
                  if (fileInputRef.current) fileInputRef.current.value = '';
                }}
              >
                Clear
              </Button>
            )}
            <Button
              variant="primary"
              size="md"
              disabled={!selectedFile}
              isLoading={isUploading}
              onClick={handleUpload}
            >
              <FileUp className="w-4 h-4 mr-1.5" />
              Process & Extract Skills
            </Button>
          </div>
        </Card>
      ) : (
        /* Extraction Results Card */
        <Card className="border-emerald-200">
          <div className="flex items-start gap-4 pb-6 border-b border-slate-100">
            <div className="w-12 h-12 rounded-xl bg-emerald-100 text-emerald-600 flex items-center justify-center shrink-0">
              <CheckCircle2 className="w-6 h-6" />
            </div>
            <div className="flex-1">
              <h3 className="text-lg font-bold text-slate-900">
                Extraction Completed Successfully!
              </h3>
              <p className="text-sm text-slate-500 mt-0.5">
                {uploadResult.file_name} • {uploadResult.metadata?.total_skills_count || 0} canonical technical skills identified across {uploadResult.metadata?.page_count || 1} pages.
              </p>
            </div>
          </div>

          {/* Categorized Skills Preview */}
          <div className="py-6 space-y-4">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Extracted Skills by Category
            </h4>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {Object.entries(uploadResult.parsed_skills || {}).map(([category, skills]) => (
                <div key={category} className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/80">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-bold text-slate-700 capitalize">
                      {category.replace('_', ' ')}
                    </span>
                    <span className="text-[11px] font-semibold text-slate-400">
                      {skills.length}
                    </span>
                  </div>
                  {skills.length === 0 ? (
                    <span className="text-xs text-slate-400 italic">None detected</span>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {skills.map((s, idx) => (
                        <Badge key={idx} category={category} size="sm">
                          {s}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Action CTAs */}
          <div className="pt-4 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-3">
            <Button
              variant="outline"
              size="md"
              onClick={() => {
                setUploadResult(null);
                setSelectedFile(null);
              }}
            >
              Upload Another Resume
            </Button>
            <Link to="/matching">
              <Button variant="primary" size="md">
                Match Against Job Postings <ArrowRight className="w-4 h-4 ml-1.5" />
              </Button>
            </Link>
          </div>
        </Card>
      )}
    </div>
  );
}
