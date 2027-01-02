import api from './api';

const GUEST_SESSION_KEY = 'veloyellow_guest_session_id';

export function getStoredGuestSessionId() {
  try {
    return localStorage.getItem(GUEST_SESSION_KEY);
  } catch {
    return null;
  }
}

export function setStoredGuestSessionId(guestSessionId) {
  if (!guestSessionId) return;
  try {
    localStorage.setItem(GUEST_SESSION_KEY, guestSessionId);
  } catch {
    // Bỏ qua nếu trình duyệt chặn localStorage
  }
}

export function clearStoredGuestSessionId() {
  try {
    localStorage.removeItem(GUEST_SESSION_KEY);
  } catch {
    // Bỏ qua nếu trình duyệt chặn localStorage
  }
}

export async function createConversation(guestSessionId = getStoredGuestSessionId()) {
  const payload = guestSessionId ? { guest_session_id: guestSessionId } : {};
  const { data } = await api.post('/chat/conversations', payload);
  if (data?.guest_session_id) {
    setStoredGuestSessionId(data.guest_session_id);
  }
  return data;
}

export async function listConversations(guestSessionId = getStoredGuestSessionId()) {
  if (!guestSessionId) return [];
  const { data } = await api.get('/chat/conversations', {
    params: { guest_session_id: guestSessionId },
  });
  return data;
}

export async function getConversationMessages(
  conversationId,
  guestSessionId = getStoredGuestSessionId(),
) {
  const { data } = await api.get(`/chat/conversations/${conversationId}/messages`, {
    params: { guest_session_id: guestSessionId },
  });
  return data;
}

export async function sendMessage(
  conversationId,
  messageText,
  guestSessionId = getStoredGuestSessionId(),
) {
  const payload = { message_text: messageText };
  if (guestSessionId) {
    payload.guest_session_id = guestSessionId;
  }
  const { data } = await api.post(
    `/chat/conversations/${conversationId}/messages`,
    payload,
  );
  if (data?.conversation?.guest_session_id) {
    setStoredGuestSessionId(data.conversation.guest_session_id);
  }
  return data;
}

export async function closeConversation(
  conversationId,
  guestSessionId = getStoredGuestSessionId(),
) {
  const { data } = await api.post(`/chat/conversations/${conversationId}/close`, {
    guest_session_id: guestSessionId,
  });
  return data;
}

export async function trackProductClick(
  messageId,
  variantId,
  guestSessionId = getStoredGuestSessionId(),
) {
  const { data } = await api.post(
    `/chat/messages/${messageId}/products/${variantId}/click`,
    { guest_session_id: guestSessionId },
  );
  return data;
}

