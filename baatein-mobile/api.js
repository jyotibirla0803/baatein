import { fetch as expoFetch } from 'expo/fetch';
import { File } from 'expo-file-system';
// Android emulator reaches your computer at 10.0.2.2. On a real phone set EXPO_PUBLIC_API.
const BASE = process.env.EXPO_PUBLIC_API || 'http://10.0.2.2:8000/api/';
export const site = (page) => BASE.replace(/api\/$/, page);
let token = null;
export const setToken = (t) => { token = t; };

export async function api(path, body) {
  const res = await fetch(BASE + path, {
    method: body ? 'POST' : 'GET',
    headers: { 'Content-Type': 'application/json', ...(token && { Authorization: `Token ${token}` }) },
    body: body && JSON.stringify(body),
  });
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const msg = data?.detail || (Array.isArray(data) ? data[0] : data && Object.values(data)[0]);
    const err = new Error(String(msg || 'Something went wrong.'));
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export async function upload(path, field, uri) {
  const form = new FormData();
  form.append(field, new File(uri));
  const res = await expoFetch(BASE + path, { method: 'POST', headers: { Authorization: `Token ${token}` }, body: form });
  if (!res.ok) throw new Error('Upload failed. Try again.');
}
