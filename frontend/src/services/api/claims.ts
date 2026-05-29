import axios from "axios"

const apiClient = axios.create({
  baseURL: "/api/v2",
})

export interface SubmitClaimPayload {
  claim_type: "car" | "health"
  policy_number: string
  description: string
  claim_amount: number
  damage_images: File[]
  document_images: File[]
}

export interface ClaimListItem {
  claim_id: string
  claim_type: "car" | "health"
  policy_number: string
  description: string
  status: string
  normalized_status?: string
  decision?: string
  approved_amount?: number
  submitted_at?: string
  processed_at?: string
  claim_amount?: number
  fraud_indicators_count?: number
  reviewer_disagreement?: boolean
}

export interface ClaimDetailResponse extends ClaimListItem {
  reasoning?: string
  claim_data?: Record<string, unknown>
  damage_image_paths?: string[]
  document_image_paths?: string[]
  pdf_paths?: string[]
  fraud_indicators?: string[]
  verification_result?: {
    fraud_score?: number
    fraud_indicators?: string[]
    coverage_valid?: boolean
    policy_limit?: number
  }
  reviewer_1_output?: { judgment?: string; justification?: string }
  reviewer_2_output?: { judgment?: string; justification?: string }
  reviewer_3_output?: { judgment?: string; justification?: string }
  verifier_output?: { final_judgment?: string; final_justification?: string }
}

export interface ClaimListResponse {
  items: ClaimListItem[]
  meta: {
    page: number
    page_size: number
    total: number
    total_pages: number
  }
}

export interface ClaimStatsResponse {
  period: "today" | "all"
  total_claims: number
  pending_review: number
  fraud_alerts: number
  avg_processing_time_seconds: number
  approval_rate: number
  total_payout: number
}

export interface ListClaimsParams {
  page?: number
  page_size?: number
  status?: string
  claim_type?: "car" | "health"
  q?: string
  has_fraud?: boolean
  sort_by?: string
  sort_order?: "asc" | "desc"
}

export const claimService = {
  submitClaim: async (payload: SubmitClaimPayload) => {
    const formData = new FormData()
    formData.append("claim_type", payload.claim_type)
    formData.append("policy_number", payload.policy_number)
    formData.append("description", payload.description)
    
    // Pack claim_amount into claim_data JSON
    const claimData = {
      claim_amount: payload.claim_amount
    }
    formData.append("claim_data", JSON.stringify(claimData))

    payload.damage_images.forEach((file) => {
      formData.append("damage_images", file)
    })
    payload.document_images.forEach((file) => {
      formData.append("pdfs", file)
    })

    const { data } = await apiClient.post("/claims", formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    })
    return data
  },

  listClaims: async (params: ListClaimsParams = {}) => {
    const { data } = await apiClient.get<ClaimListResponse>("/claims", { params })
    return data
  },

  getClaim: async (claimId: string) => {
    const { data } = await apiClient.get<ClaimDetailResponse>(`/claims/${claimId}`)
    return data
  },

  getClaimTrace: async (claimId: string) => {
    const { data } = await apiClient.get(`/claims/${claimId}/trace`)
    return data as { claim_id: string; run_id: string; traces: Array<Record<string, unknown>> }
  },

  getStats: async (period: "today" | "all" = "today") => {
    const { data } = await apiClient.get<ClaimStatsResponse>("/claims/stats", {
      params: { period },
    })
    return data
  },
}
