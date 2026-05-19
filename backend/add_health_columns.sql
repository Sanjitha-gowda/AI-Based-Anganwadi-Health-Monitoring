-- Add health-related columns to the children table
-- Run this SQL script in your MySQL database

-- Check and add weight column (fix typo if needed)
-- First, check if 'weigth' typo exists
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'children' 
    AND COLUMN_NAME = 'weigth'
);

-- Fix typo if it exists
SET @sql = IF(@column_exists > 0,
    'ALTER TABLE children CHANGE COLUMN weigth weight DECIMAL(5,2)',
    'SELECT "weight column typo not found" as message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Add weight column if it doesn't exist
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'children' 
    AND COLUMN_NAME = 'weight'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE children ADD COLUMN weight DECIMAL(5,2)',
    'SELECT "weight column already exists" as message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Add height column if it doesn't exist
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'children' 
    AND COLUMN_NAME = 'height'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE children ADD COLUMN height DECIMAL(5,2)',
    'SELECT "height column already exists" as message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Add head_circumference column if it doesn't exist
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'children' 
    AND COLUMN_NAME = 'head_circumference'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE children ADD COLUMN head_circumference DECIMAL(5,2)',
    'SELECT "head_circumference column already exists" as message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Add growth_status column if it doesn't exist
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'children' 
    AND COLUMN_NAME = 'growth_status'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE children ADD COLUMN growth_status VARCHAR(50)',
    'SELECT "growth_status column already exists" as message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Add health_notes column if it doesn't exist
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'children' 
    AND COLUMN_NAME = 'health_notes'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE children ADD COLUMN health_notes TEXT',
    'SELECT "health_notes column already exists" as message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Verify columns were added
SELECT 
    COLUMN_NAME, 
    DATA_TYPE, 
    COLUMN_TYPE 
FROM INFORMATION_SCHEMA.COLUMNS 
WHERE TABLE_SCHEMA = DATABASE() 
AND TABLE_NAME = 'children' 
AND COLUMN_NAME IN ('weight', 'height', 'head_circumference', 'growth_status', 'health_notes')
ORDER BY COLUMN_NAME;

