import axios, { type AxiosRequestConfig } from 'axios';

import { requestCopy, requestLanguage } from './requestLanguage';
import type { ApiEnvelope } from '../types/api';
import type { SampleItem } from '../types/sample';

export class ApiClientError extends Error {
  code: number;
  detail?: unknown;
  status?: number;

  constructor(message: string, code: number, detail?: unknown, status?: number) {
    super(message);
    this.name = 'ApiClientError';
    this.code = code;
    this.detail = detail;
    this.status = status;
  }
}

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '/api/v1',
  timeout: 5000,
});

export async function requestApi<T>(config: AxiosRequestConfig): Promise<T> {
  const language = requestLanguage();
  const copy = requestCopy(language);
  let response;
  try {
    response = await apiClient.request<ApiEnvelope<T>>({
      ...config,
      headers: { ...config.headers, 'Accept-Language': language },
    });
  } catch (cause) {
    if (!axios.isAxiosError<ApiEnvelope<T>>(cause)) throw new Error(copy.invalid);
    if (!cause.response) {
      if (cause.code === 'ECONNABORTED' || cause.code === 'ETIMEDOUT') throw new Error(copy.timeout);
      if (cause.code === 'ERR_NETWORK') throw new Error(copy.network);
      throw new Error(copy.invalid);
    }
    response = cause.response;
  }

  const body = response.data;
  if (Number.isInteger(body?.code) && body.code !== 0 &&
      typeof body.message === 'string' && body.message.trim()) {
    throw new ApiClientError(body.message, body.code, body.detail, response.status);
  }

  const isSuccessStatus = response.status >= 200 && response.status < 300;
  if (isSuccessStatus && body?.code === 0 && body.message === 'success' && 'data' in body) {
    return body.data;
  }
  throw new Error(copy.invalid);
}

export function fetchSamples(): Promise<SampleItem[]> {
  return requestApi<SampleItem[]>({ method: 'GET', url: '/samples' });
}
