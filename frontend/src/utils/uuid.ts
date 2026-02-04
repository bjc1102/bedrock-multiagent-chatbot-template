/**
 * UUID 생성 유틸리티.
 * HTTP 환경에서 crypto.randomUUID()가 작동하지 않는 경우를 위한 폴백.
 */

export function generateUUID(): string {
  // crypto.randomUUID()가 사용 가능하면 사용 (HTTPS 환경)
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }

  // 폴백: Math.random 기반 UUID v4 생성
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    const v = c === 'x' ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}
