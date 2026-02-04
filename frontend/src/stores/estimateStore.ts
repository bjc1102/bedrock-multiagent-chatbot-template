/**
 * 견적 파일 상태 관리 (Zustand).
 *
 * conversation_id에 연결된 파일 정보를 관리합니다.
 */

import { create } from 'zustand';
import type { FileMetadata } from '../api/estimate';

export type FileStatus = 'idle' | 'uploading' | 'uploaded' | 'error';

export interface UploadedFile {
  fileId: string;
  fileName: string;
  fileType: string;
  sizeMb: number;
}

interface EstimateState {
  file: UploadedFile | null;
  metadata: FileMetadata | null;
  status: FileStatus;
  errorMessage?: string;
  isEstimateMode: boolean;

  setFile: (file: UploadedFile, metadata?: FileMetadata) => void;
  setStatus: (status: FileStatus, errorMessage?: string) => void;
  clearFile: () => void;
  setEstimateMode: (mode: boolean) => void;
}

export const useEstimateStore = create<EstimateState>((set) => ({
  file: null,
  metadata: null,
  status: 'idle',
  errorMessage: undefined,
  isEstimateMode: false,

  setFile: (file, metadata) => {
    set({ file, metadata: metadata ?? null, status: 'uploaded', errorMessage: undefined });
  },

  setStatus: (status, errorMessage) => {
    set({ status, errorMessage });
  },

  clearFile: () => {
    set({ file: null, metadata: null, status: 'idle', errorMessage: undefined });
  },

  setEstimateMode: (mode) => {
    set({ isEstimateMode: mode });
  },
}));
