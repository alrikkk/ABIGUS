export type CarrierName = "png" | "wav";

export interface CarrierInfo {
  name: CarrierName;
  display_name: string;
  extension: string;
  media_type: string;
  description: string;
}

export interface CarriersResponse {
  max_encode_bytes: number;
  max_decode_bytes: number;
  carriers: CarrierInfo[];
}

export interface HealthResponse {
  status: string;
  service: string;
  container_version: number;
}

export interface EncodeResult {
  blobUrl: string;
  carrier: CarrierName;
  downloadFilename: string;
  originalFilename: string;
  originalSize: number;
  carrierSize: number;
  mediaType: string;
}

export interface DecodeResult {
  blobUrl: string;
  carrier: string;
  recoveredFilename: string;
  originalSize: number;
  format: string;
  integrity: string;
}
