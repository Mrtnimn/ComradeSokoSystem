/**
 * Parse Axios / DRF error responses into general and field-level message arrays.
 * Built against real DRF shapes: { field: [...] }, { detail: "..." }, { non_field_errors: [...] }.
 */
export function getErrorMessages(error) {
  const result = {
    general: [],
    fields: {},
  };

  if (!error) {
    result.general.push('Something went wrong. Please try again.');
    return result;
  }

  if (!error.response) {
    if (error.code === 'ECONNABORTED') {
      result.general.push(
        'The request timed out. The server may still be waking up — please try again.'
      );
    } else {
      result.general.push(
        'Unable to reach the server. Check your internet connection and try again.'
      );
    }
    return result;
  }

  const { status, data } = error.response;

  if (status === 429) {
    result.general.push('Too many requests. Please wait a moment and try again.');
    return result;
  }

  if (status >= 500) {
    result.general.push('The server hit an error. Please try again in a moment.');
    return result;
  }

  if (data && typeof data === 'object' && !Array.isArray(data)) {
    if (data.detail) {
      const details = Array.isArray(data.detail) ? data.detail : [data.detail];
      result.general.push(...details.map(String));
    }

    if (data.non_field_errors) {
      const nonField = Array.isArray(data.non_field_errors)
        ? data.non_field_errors
        : [data.non_field_errors];
      result.general.push(...nonField.map(String));
    }

    for (const [key, value] of Object.entries(data)) {
      if (key === 'detail' || key === 'non_field_errors') {
        continue;
      }
      if (Array.isArray(value)) {
        result.fields[key] = value.map(String);
      } else if (value !== null && value !== undefined) {
        result.fields[key] = [String(value)];
      }
    }
  } else if (typeof data === 'string' && data.trim()) {
    result.general.push(data.trim());
  }

  if (result.general.length === 0 && Object.keys(result.fields).length === 0) {
    result.general.push('Request failed. Please check your input and try again.');
  }

  return result;
}
