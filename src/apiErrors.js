export async function getApiErrorMessage(response, fallback) {
  try {
    const data = await response.json()
    const detail = data.detail
    if (typeof detail === 'string' && detail.trim()) return detail
    if (Array.isArray(detail)) {
      const messages = detail.map((item) => item.msg).filter(Boolean)
      if (messages.length) return messages.join(' ')
    }
    if (typeof data.error === 'string' && data.error.trim()) return data.error
  } catch {
    // Keep the caller's fallback when an error response is not JSON.
  }
  return `${fallback} (HTTP ${response.status})`
}
