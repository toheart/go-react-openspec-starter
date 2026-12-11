const COPY = {
  en: {
    network: 'Could not reach the service. Check your connection.',
    timeout: 'The request timed out. Check the current status before trying again.',
    invalid: 'The service returned an unexpected response. Please check again later.',
    retry: 'Try again',
  },
  'zh-CN': {
    network: '无法连接服务，请检查网络连接。',
    timeout: '请求超时，请先确认当前状态，再决定是否重试。',
    invalid: '服务返回了异常响应，请稍后查看。',
    retry: '重试',
  },
} as const;

export function requestLanguage(): keyof typeof COPY {
  for (const tag of [...navigator.languages, navigator.language]) {
    const language = tag.toLowerCase().split('-')[0];
    if (language === 'zh') return 'zh-CN';
    if (language === 'en') return 'en';
  }
  return 'en';
}

export function requestCopy(language = requestLanguage()): (typeof COPY)[keyof typeof COPY] {
  return COPY[language];
}
