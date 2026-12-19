const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export const ALLOWED_EXTENSIONS = [".md", ".markdown", ".pdf"];
export const MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB

/**
 * Validates a spec file (.md, .markdown, .pdf) before upload.
 * @param {File} file
 * @returns {string | null} Error message, or null if valid.
 */
export function validateSpecFile(file) {
	const lowerName = file.name.toLowerCase();
	const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
	if (!hasValidExt) {
		return `Unsupported file type. Please upload a Markdown (.md) or PDF (.pdf) file.`;
	}
	if (file.size > MAX_FILE_SIZE_BYTES) {
		return `File is too large (${(file.size / (1024 * 1024)).toFixed(1)} MB). Max size is 10 MB.`;
	}
	return null;
}

/**
 * Sends the spec prompt and/or .md/.pdf file to the backend for text extraction
 * and Layer 1 AI WBS Decomposition + Pre-Mortem Critique.
 *
 * @param {{ projectTitle?: string, prompt?: string, file?: File | null}} payload
 * @returns {Promise<object>}
 */
export async function submitWbsSpec({
	projectTitle = "",
	prompt = "",
	file = null,
}) {
	const formData = new FormData();
	if (projectTitle.trim()) {
		formData.append("project_title", projectTitle.trim());
	}
	if (prompt.trim()) {
		formData.append("prompt", prompt.trim());
	}
	if (file) {
		formData.append("file", file);
	}

	const response = await fetch(`${API_BASE}/api/v1/wbs/decompose`, {
		method: "POST",
		body: formData,
	});

	if (!response.ok) {
		let detail = `Request failed with status ${response.status}`;
		try {
			const errBody = await response.json();
			if (errBody?.detail) {
				detail =
					typeof errBody.detail === "string"
						? errBody.detail
						: JSON.stringify(errBody.detail);
			}
		} catch {
			// ignore non-JSON error body
		}
		throw new Error(detail);
	}

	return response.json();
}
