export interface ApiEnvelope<T = unknown> {
  code: number;
  message: string;
  status: "success" | "error";
  data: T;
}

/** Portal / Admin list 接口统一分页响应 */
export interface PaginatedListResponse<T> {
  infoLists: T[];
  totalNumber: string;
  pageNumber: number;
  pageSize: number;
}

export class ApiError extends Error {
  readonly code: number;
  readonly requestId?: string;

  constructor(message: string, code: number, requestId?: string) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.requestId = requestId;
  }
}
