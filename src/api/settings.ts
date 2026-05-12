import client from './client'

export interface AppSettings {
  omnivoice_model_id: string
  omnivoice_device: string
  omnivoice_dtype: string
  tts_num_steps: number
  tts_guidance_scale: number
  tts_speed: number
  segment_target_chars: number
  segment_max_chars: number
}

export async function getSettings(): Promise<AppSettings> {
  const { data } = await client.get('/settings')
  return data
}

export async function updateSettings(payload: Partial<AppSettings>): Promise<AppSettings> {
  const { data } = await client.patch('/settings', payload)
  return data
}
