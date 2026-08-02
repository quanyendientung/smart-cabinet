-- Smart Cabinet Database Initialization Script
-- Runs on first container start

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create custom types
DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('administrator', 'pharmacist', 'nurse', 'technician');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE entity_status AS ENUM ('active', 'inactive', 'locked', 'pending');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE controlled_level AS ENUM ('none', 'schedule_1', 'schedule_2', 'schedule_3', 'schedule_4', 'schedule_5');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE order_status AS ENUM ('pending', 'in_progress', 'dispensed', 'partially_dispensed', 'cancelled', 'expired');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE audit_severity AS ENUM ('debug', 'info', 'warning', 'error', 'critical');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE device_status AS ENUM ('active', 'inactive', 'maintenance', 'error');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_employee_code ON users(employee_code);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);

CREATE INDEX IF NOT EXISTS idx_orders_device ON orders(device_id);
CREATE INDEX IF NOT EXISTS idx_orders_patient ON orders(patient_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_controlled ON orders(controlled_level);

CREATE INDEX IF NOT EXISTS idx_audit_device ON audit_events(device_id);
CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_events(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_type ON audit_events(event_type);
CREATE INDEX IF NOT EXISTS idx_audit_severity ON audit_events(severity);
CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_events(timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_dispense_device ON dispense_events(device_id);
CREATE INDEX IF NOT EXISTS idx_dispense_user ON dispense_events(user_id);
CREATE INDEX IF NOT EXISTS idx_dispense_order ON dispense_events(order_id);

CREATE INDEX IF NOT EXISTS idx_sync_device ON sync_log(device_id);
CREATE INDEX IF NOT EXISTS idx_sync_timestamp ON sync_log(timestamp DESC);

-- Create function for automatic timestamp updates
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at
DROP TRIGGER IF EXISTS update_users_updated_at ON users;
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_orders_updated_at ON orders;
CREATE TRIGGER update_orders_updated_at BEFORE UPDATE ON orders
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_devices_updated_at ON devices;
CREATE TRIGGER update_devices_updated_at BEFORE UPDATE ON devices
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Create function to log audit events
CREATE OR REPLACE FUNCTION log_audit_event()
RETURNS TRIGGER AS $$
BEGIN
    -- Additional logging logic can be added here
    -- For example, sending to external logging service
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create function to check controlled substance rules
CREATE OR REPLACE FUNCTION check_controlled_medication()
RETURNS TRIGGER AS $$
BEGIN
    -- Validate two-person verification for controlled substances
    IF NEW.controlled_level IN ('schedule_2', 'schedule_3') THEN
        IF NEW.two_person_verified = FALSE THEN
            RAISE EXCEPTION 'Two-person verification required for controlled substances';
        END IF;
    END IF;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create view for active orders
CREATE OR REPLACE VIEW active_orders AS
SELECT 
    o.*,
    u.full_name AS user_name,
    d.device_name
FROM orders o
LEFT JOIN users u ON o.created_by = u.id
LEFT JOIN devices d ON o.device_id = d.id
WHERE o.status IN ('pending', 'in_progress');

-- Create view for audit summary
CREATE OR REPLACE VIEW audit_summary AS
SELECT 
    DATE(timestamp) AS date,
    event_type,
    severity,
    COUNT(*) AS count
FROM audit_events
WHERE timestamp > NOW() - INTERVAL '30 days'
GROUP BY DATE(timestamp), event_type, severity
ORDER BY date DESC;

-- Create view for dispense statistics
CREATE OR REPLACE VIEW dispense_stats AS
SELECT 
    DATE(d.timestamp) AS date,
    o.drug_name,
    o.controlled_level,
    COUNT(*) AS dispense_count,
    SUM(d.quantity) AS total_quantity
FROM dispense_events d
JOIN orders o ON d.order_id = o.id
WHERE d.timestamp > NOW() - INTERVAL '30 days'
GROUP BY DATE(d.timestamp), o.drug_name, o.controlled_level
ORDER BY date DESC;

-- Grant permissions (if using non-postgres user)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_user;

-- Insert default admin user (password: admin123 - CHANGE THIS!)
-- Note: This should be done through the application, not here
-- INSERT INTO users (id, employee_code, username, email, hashed_password, full_name, role, status)
-- VALUES ('system-admin', 'ADMIN001', 'admin', 'admin@hospital.local', 
--         'hashed_password_here', 'System Administrator', 'administrator', 'active');

COMMENT ON TABLE users IS 'System users including nurses, pharmacists, and administrators';
COMMENT ON TABLE devices IS 'Smart cabinet devices and their configuration';
COMMENT ON TABLE orders IS 'Medication orders synced from HIS';
COMMENT ON TABLE audit_events IS 'Audit trail for all system events';
COMMENT ON TABLE dispense_events IS 'Individual dispense transactions';
COMMENT ON TABLE sync_log IS 'Edge-backend synchronization records';
