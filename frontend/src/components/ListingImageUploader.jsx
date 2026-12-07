import { useState } from 'react';
import { getErrorMessages } from '../api/errors';
import { uploadListingImage } from '../api/listings';
import { getCloudinaryUrl } from '../utils/format';

export default function ListingImageUploader({ imageUrls, onChange }) {
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');

  async function handleFileSelect(event) {
    const remaining = Math.max(0, 5 - imageUrls.length);
    const files = Array.from(event.target.files || []).slice(0, remaining);
    if (files.length === 0) {
      return;
    }
    setUploadError('');
    setUploading(true);

    try {
      const uploaded = [];
      for (const file of files) {
        const url = await uploadListingImage(file);
        uploaded.push(url);
      }
      onChange([...imageUrls, ...uploaded]);
    } catch (err) {
      setUploadError(
        getErrorMessages(
          err,
          'Image upload is unavailable right now. You can still post your listing without photos.',
        )[0],
      );
    } finally {
      setUploading(false);
      event.target.value = '';
    }
  }

  function handleRemove(urlToRemove) {
    onChange(imageUrls.filter((url) => url !== urlToRemove));
  }

  return (
    <div className="uploader-block">
      <label htmlFor="listing-photos">Photos (optional)</label>
      <input
        id="listing-photos"
        type="file"
        accept="image/*"
        multiple
        disabled={uploading || imageUrls.length >= 5}
        onChange={handleFileSelect}
      />
      <p className="field-hint">
        Upload up to 5 photos (JPG, PNG, WebP) directly to Cloudinary. The first photo becomes the cover.
      </p>

      {uploading ? (
        <p className="field-hint" role="status">
          Uploading photo(s)...
        </p>
      ) : null}

      {uploadError ? (
        <p className="form-error" role="alert">
          {uploadError}
        </p>
      ) : null}

      {imageUrls.length > 0 ? (
        <div className="uploader-previews">
          {imageUrls.map((url, index) => (
            <div key={url} className="uploader-preview-item">
              <img
                src={getCloudinaryUrl(url, { width: 240, height: 180 })}
                alt={`Listing preview ${index + 1}`}
              />
              <button
                type="button"
                className="uploader-remove-btn"
                onClick={() => handleRemove(url)}
              >
                Remove
              </button>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}
