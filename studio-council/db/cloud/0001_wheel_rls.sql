ALTER TABLE wheel.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE wheel.wheel_seats ENABLE ROW LEVEL SECURITY;
ALTER TABLE wheel.ripple_edges ENABLE ROW LEVEL SECURITY;
CREATE POLICY projects_service ON wheel.projects FOR SELECT TO service_role USING (true);
CREATE POLICY seats_service ON wheel.wheel_seats FOR SELECT TO service_role USING (true);
CREATE POLICY edges_service ON wheel.ripple_edges FOR SELECT TO service_role USING (true);
