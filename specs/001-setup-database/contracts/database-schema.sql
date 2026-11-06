-- ============================================================================
-- SnapBooth — Foundational Database Schema (PostgreSQL 16+)
-- Feature: 001-setup-database
-- Generated: 2026-11-06
-- ============================================================================

-- Kích hoạt tiện ích tạo UUID ngẫu nhiên
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Bảng users (Tài khoản Host và Admin)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'host' CHECK (role IN ('admin', 'host')),
    avatar_url TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users (email);
CREATE INDEX IF NOT EXISTS idx_users_deleted ON users (deleted_at);

-- 2. Bảng events (Sự kiện Photobooth)
CREATE TABLE IF NOT EXISTS events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    host_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(150) NOT NULL,
    description TEXT,
    event_code VARCHAR(8) NOT NULL UNIQUE,
    qr_code_url TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'active', 'locked', 'archived')),
    is_moderated BOOLEAN NOT NULL DEFAULT FALSE,
    countdown_sec INTEGER NOT NULL DEFAULT 5 CHECK (countdown_sec IN (3, 5, 10)),
    allowed_layouts JSONB NOT NULL DEFAULT '["1x4", "2x2"]'::jsonb,
    start_time TIMESTAMPTZ,
    end_time TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_events_code ON events (event_code);
CREATE INDEX IF NOT EXISTS idx_events_host ON events (host_id);
CREATE INDEX IF NOT EXISTS idx_events_status_deleted ON events (status, deleted_at);

-- 3. Bảng guest_sessions (Phiên tham gia của khách qua QR)
CREATE TABLE IF NOT EXISTS guest_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    display_name VARCHAR(60) NOT NULL DEFAULT 'Khách tham gia',
    device_fingerprint TEXT,
    token_hash VARCHAR(255) NOT NULL UNIQUE,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_active_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_guest_sessions_event ON guest_sessions (event_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_guest_sessions_token ON guest_sessions (token_hash);

-- 4. Bảng photos (Dải ảnh chụp đã xuất bản)
CREATE TABLE IF NOT EXISTS photos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    guest_session_id UUID REFERENCES guest_sessions(id) ON DELETE SET NULL,
    public_id VARCHAR(255) NOT NULL,
    uploader_name VARCHAR(60) NOT NULL,
    image_url TEXT NOT NULL,
    thumbnail_url TEXT NOT NULL,
    layout_type VARCHAR(20) NOT NULL DEFAULT '1x4' CHECK (layout_type IN ('1x4', '2x2', 'polaroid', 'single')),
    status VARCHAR(20) NOT NULL DEFAULT 'approved' CHECK (status IN ('pending', 'approved', 'rejected')),
    is_favorite BOOLEAN NOT NULL DEFAULT FALSE,
    canvas_metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_photos_event_status_created ON photos (event_id, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_photos_public_id ON photos (public_id);
CREATE INDEX IF NOT EXISTS idx_photos_deleted ON photos (deleted_at);

-- 5. Bảng assets (Sticker, khung ảnh, filter trang trí)
CREATE TABLE IF NOT EXISTS assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    public_id VARCHAR(255) NOT NULL,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(30) NOT NULL CHECK (type IN ('sticker', 'frame', 'filter', 'background')),
    file_url TEXT NOT NULL,
    preview_url TEXT,
    tags JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_system BOOLEAN NOT NULL DEFAULT TRUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_assets_type_active ON assets (type, is_active);
CREATE INDEX IF NOT EXISTS idx_assets_public_id ON assets (public_id);
CREATE INDEX IF NOT EXISTS idx_assets_tags_gin ON assets USING gin (tags);

-- 6. Bảng photo_reactions (Tương tác cảm xúc trên ảnh)
CREATE TABLE IF NOT EXISTS photo_reactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    photo_id UUID NOT NULL REFERENCES photos(id) ON DELETE CASCADE,
    guest_session_id UUID NOT NULL REFERENCES guest_sessions(id) ON DELETE CASCADE,
    reaction_type VARCHAR(20) NOT NULL DEFAULT 'heart' CHECK (reaction_type IN ('heart', 'fire', 'cheer')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_reactions_photo ON photo_reactions (photo_id);

-- 7. Bảng reports (Báo cáo vi phạm nội dung)
CREATE TABLE IF NOT EXISTS reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    photo_id UUID NOT NULL REFERENCES photos(id) ON DELETE CASCADE,
    reporter_name VARCHAR(60) NOT NULL,
    reason TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'reviewed', 'dismissed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_reports_photo ON reports (photo_id);

-- 8. Bảng audit_logs (Nhật ký hành động quản trị)
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    target_type VARCHAR(50) NOT NULL,
    target_id VARCHAR(64) NOT NULL,
    details JSONB,
    ip_address VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_user ON audit_logs (user_id);
