CREATE DATABASE IF NOT EXISTS fotodb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE fotodb;

CREATE TABLE IF NOT EXISTS photos (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    file_path       VARCHAR(1024) NOT NULL UNIQUE,
    file_name       VARCHAR(255) NOT NULL,
    file_size       BIGINT UNSIGNED,
    file_hash       CHAR(64),
    mime_type       VARCHAR(100),
    width           INT UNSIGNED,
    height          INT UNSIGNED,
    taken_at        DATETIME NULL,
    camera_make     VARCHAR(100),
    camera_model    VARCHAR(100),
    lens_model      VARCHAR(100),
    iso             INT UNSIGNED,
    aperture        DECIMAL(5,2),
    shutter_speed   VARCHAR(32),
    focal_length    DECIMAL(6,2),
    gps_latitude    DECIMAL(10,8),
    gps_longitude   DECIMAL(11,8),
    country         VARCHAR(2)  NULL COMMENT 'ISO 3166-1 alpha-2',
    location        VARCHAR(255) NULL COMMENT 'village/town/national park/county',
    INDEX idx_photos_country (country),
    description     TEXT,
    thumbnail       LONGBLOB,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_file_hash (file_hash),
    INDEX idx_taken_at (taken_at),
    INDEX idx_camera_model (camera_model)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS photo_persons (
    id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    photo_id    BIGINT UNSIGNED NOT NULL,
    name        VARCHAR(255) NOT NULL,
    area_x      DECIMAL(9,6) NOT NULL DEFAULT 0,
    area_y      DECIMAL(9,6) NOT NULL DEFAULT 0,
    area_w      DECIMAL(9,6) NOT NULL DEFAULT 0,
    area_h      DECIMAL(9,6) NOT NULL DEFAULT 0,
    CONSTRAINT fk_persons_photo FOREIGN KEY (photo_id) REFERENCES photos(id) ON DELETE CASCADE,
    INDEX idx_person_name (name),
    INDEX idx_person_photo (photo_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS photo_subjects (
    id        BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    photo_id  BIGINT UNSIGNED NOT NULL,
    subject   VARCHAR(100) NOT NULL,
    CONSTRAINT fk_subjects_photo FOREIGN KEY (photo_id) REFERENCES photos(id) ON DELETE CASCADE,
    INDEX idx_subject_name (subject),
    INDEX idx_subject_photo (photo_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS countries (
    iso_code  CHAR(2)      NOT NULL PRIMARY KEY COMMENT 'ISO 3166-1 alpha-2, bv. NL, US',
    name_nl   VARCHAR(100) NOT NULL COMMENT 'Nederlandse landnaam'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO countries (iso_code, name_nl) VALUES
('NL', 'Nederland'), ('US', 'Verenigde Staten'), ('DE', 'Duitsland'),
('FR', 'Frankrijk'), ('BE', 'België'), ('GB', 'Verenigd Koninkrijk'),
('ES', 'Spanje'), ('IT', 'Italië'), ('CH', 'Zwitserland'), ('AT', 'Oostenrijk')
ON DUPLICATE KEY UPDATE name_nl = VALUES(name_nl);
