import { useRef, useState } from 'react'
import { resolveImageUrl, uploadFoodImage } from '../services/api'

const MAX_BYTES = 5 * 1024 * 1024
const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp']

/**
 * Food photo picker: upload a file (stored on our server) or paste an
 * external image URL. Calls onChange(imageUrl) with the value to save.
 */
function ImageUploadField({ value, onChange, onUploadingChange }) {
  const inputRef = useRef(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [showUrlInput, setShowUrlInput] = useState(
    Boolean(value) && !value.startsWith('/uploads/'),
  )

  function setBusy(busy) {
    setUploading(busy)
    onUploadingChange?.(busy)
  }

  async function handleFile(event) {
    const file = event.target.files?.[0]
    event.target.value = '' // allow choosing the same file again
    if (!file) return

    setError('')

    // Quick checks here for a fast message; the server checks again.
    if (!ACCEPTED_TYPES.includes(file.type)) {
      setError('Please choose a JPEG, PNG or WebP image.')
      return
    }
    if (file.size > MAX_BYTES) {
      setError('Image is too large. The maximum size is 5 MB.')
      return
    }

    setBusy(true)
    try {
      onChange(await uploadFoodImage(file))
      setShowUrlInput(false)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const preview = resolveImageUrl(value)

  return (
    <div className="form-group">
      <label>Food Photo</label>

      <div className="image-upload">
        <div className="image-upload-preview">
          {preview ? (
            <img src={preview} alt="Food preview" />
          ) : (
            <span>No photo</span>
          )}
        </div>

        <div className="image-upload-actions">
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPTED_TYPES.join(',')}
            onChange={handleFile}
            hidden
          />

          <button
            type="button"
            className="secondary-button"
            onClick={() => inputRef.current?.click()}
            disabled={uploading}
          >
            {uploading ? 'Uploading…' : value ? 'Replace Photo' : 'Upload Photo'}
          </button>

          {value && !uploading && (
            <button type="button" className="link-button" onClick={() => onChange('')}>
              Remove photo
            </button>
          )}

          <button
            type="button"
            className="link-button"
            onClick={() => setShowUrlInput((shown) => !shown)}
          >
            {showUrlInput ? 'Hide URL field' : 'Use an image URL instead'}
          </button>

          <small>JPEG, PNG or WebP, up to 5 MB.</small>
        </div>
      </div>

      {showUrlInput && (
        <input
          type="url"
          value={value.startsWith('/uploads/') ? '' : value}
          onChange={(event) => onChange(event.target.value)}
          placeholder="https://example.com/photo.jpg"
        />
      )}

      {error && <div className="login-error">{error}</div>}
    </div>
  )
}

export default ImageUploadField
