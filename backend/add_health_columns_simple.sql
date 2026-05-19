-- Add health-related columns to the children table
-- Run this SQL script in your MySQL database
-- If a column already exists, you'll get an error but that's okay - just ignore it

-- Fix weight column typo if it exists (change 'weigth' to 'weight')
-- If the error says column doesn't exist, that's fine - just continue
ALTER TABLE children CHANGE COLUMN weigth weight DECIMAL(5,2);

-- Add health columns (ignore errors if columns already exist)
ALTER TABLE children ADD COLUMN weight DECIMAL(5,2);
ALTER TABLE children ADD COLUMN height DECIMAL(5,2);
ALTER TABLE children ADD COLUMN head_circumference DECIMAL(5,2);
ALTER TABLE children ADD COLUMN growth_status VARCHAR(50);
ALTER TABLE children ADD COLUMN health_notes TEXT;

-- Verify columns exist
DESCRIBE children;

