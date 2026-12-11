import { AxiosError, AxiosHeaders, type AxiosAdapter } from 'axios';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { requestApi } from './api';

function reply(status: number, data: unknown): AxiosAdapter {
  return async (config) => {
    const response = { config, data, headers: new AxiosHeaders(), status, statusText: '' };
    if (status >= 400) throw new AxiosError('HTTP error', 'ERR_BAD_RESPONSE', config, undefined, response);
    return response;
  };
}

afterEach(() => vi.unstubAllGlobals());

describe('API 响应契约', () => {
  it.each([200, 403, 500])('HTTP %i 保留后端业务码、原文与字段详情', async (status) => {
    const error = { code: 210001, message: '这张变更单已撤回。', detail: { field: 'state' } };
    await expect(requestApi({ adapter: reply(status, error) })).rejects.toMatchObject({
      name: 'ApiClientError', status, ...error,
    });
  });

  it('随请求传递浏览器首选的受支持语言', async () => {
    vi.stubGlobal('navigator', { languages: ['de', 'zh-Hans'], language: 'de' });
    const adapter: AxiosAdapter = (config) => reply(200, {
      code: 0, message: 'success', data: config.headers.get('Accept-Language'),
    })(config);
    await expect(requestApi({ adapter })).resolves.toBe('zh-CN');
  });

  it.each([
    [502, '<html>private upstream diagnostics</html>'],
    [500, { code: 0, message: 'success', data: 'invalid' }],
    [200, { code: 123456, message: '  ' }],
    [200, { message: 'internal diagnostics' }],
    [200, { code: 0, data: [] }],
  ])('非标准响应使用本地提示', async (status, data) => {
    await expect(requestApi({ adapter: reply(Number(status), data) })).rejects.toThrow(
      'The service returned an unexpected response.',
    );
  });

  it.each([
    ['ERR_NETWORK', '无法连接服务，请检查网络连接。'],
    ['ECONNABORTED', '请求超时，请先确认当前状态，再决定是否重试。'],
    ['ETIMEDOUT', '请求超时，请先确认当前状态，再决定是否重试。'],
  ])('无响应时按客户端语言展示 %s 提示', async (code, message) => {
    vi.stubGlobal('navigator', { languages: ['zh-CN'], language: 'zh-CN' });
    const adapter: AxiosAdapter = async () => { throw new AxiosError('private diagnostics', code); };
    await expect(requestApi({ adapter })).rejects.toThrow(message);
  });
});
