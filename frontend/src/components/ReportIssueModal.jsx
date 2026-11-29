import React, { useState } from "react";
import { api } from "../api";

const CATEGORIES = [
  "Plumbing & Water",
  "Electrical & Lighting",
  "IT & Classroom Tech",
  "Network & Wi-Fi",
  "Hostel & Sanitation",
  "Safety & Security",
];

const PRIORITIES = [
  { value: "CRITICAL", label: "CRITICAL — 2 Hours SLA" },
  { value: "HIGH", label: "HIGH — 6 Hours SLA" },
  { value: "MEDIUM", label: "MEDIUM — 24 Hours SLA" },
  { value: "LOW", label: "LOW — 48 Hours SLA" },
];

export default function ReportIssueModal({ onClose, onCreated }) {
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState(CATEGORIES[0]);
  const [location, setLocation] = useState("");
  const [priority, setPriority] = useState("HIGH");
  const [customSla, setCustomSla] = useState("");
  const [description, setDescription] = useState("");
  const [imageFile, setImageFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function handleFileChange(e) {
    const file = e.target.files?.[0];
    if (!file) {
      setImageFile(null);
      setPreviewUrl("");
      return;
    }
    setImageFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append("title", title);
      formData.append("category", category);
      formData.append("location", location);
      formData.append("priority", priority);
      formData.append("description", description);
      if (customSla && Number(customSla) > 0) {
        formData.append("custom_sla_minutes", String(Number(customSla)));
      }
      if (imageFile) {
        formData.append("image", imageFile);
      }
      const created = await api.createIssue(formData);
      onCreated(created);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>Report Campus Issue</h3>
          <button type="button" className="close-btn" onClick={onClose}>&times;</button>
        </div>

        <form className="modal-body" onSubmit={handleSubmit}>
          {error && <div className="alert-error">{error}</div>}

          <label className="field">
            Issue Title
            <input
              type="text"
              required
              minLength={3}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Broken AC & Water Dripping in Seminar Hall 2"
            />
          </label>

          <div className="form-row-2">
            <label className="field">
              Category
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </label>

            <label className="field">
              Exact Campus Location
              <input
                type="text"
                required
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="e.g. Engineering Block - Room 204"
              />
            </label>
          </div>

          <div className="form-row-2">
            <label className="field">
              Priority &amp; Time Limit (SLA)
              <select value={priority} onChange={(e) => setPriority(e.target.value)}>
                {PRIORITIES.map((p) => (
                  <option key={p.value} value={p.value}>{p.label}</option>
                ))}
              </select>
            </label>

            <label className="field">
              Custom SLA Minutes (Optional Demo Override)
              <input
                type="number"
                min={1}
                max={10080}
                value={customSla}
                onChange={(e) => setCustomSla(e.target.value)}
                placeholder="Leave blank for default SLA (e.g. 1 for fast demo)"
              />
            </label>
          </div>

          <label className="field">
            Issue Description
            <textarea
              required
              minLength={5}
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe what happened, severity, and impact on students..."
            />
          </label>

          <label className="field">
            Upload Issue Photo (JPG, PNG, WEBP, SVG)
            <input type="file" accept="image/*" onChange={handleFileChange} />
          </label>

          {previewUrl && (
            <img src={previewUrl} alt="Issue upload preview" className="upload-preview" />
          )}

          <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Submitting..." : "Submit Issue to Level 1 Staff"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
