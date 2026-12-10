SET TimeZone='UTC';
CREATE OR REPLACE SECRET look_proxy (TYPE s3, ENDPOINT 'look.int.exe.xyz', URL_STYLE 'path', SCOPE 's3://look/');
CREATE OR REPLACE VIEW http_requests AS FROM iceberg_scan('s3://look/http_requests', allow_moved_paths=true);
CREATE OR REPLACE VIEW vm_metrics AS FROM iceberg_scan('s3://look/vm_metrics', allow_moved_paths=true);
CREATE OR REPLACE VIEW ssh_access AS FROM iceberg_scan('s3://look/ssh_access', allow_moved_paths=true);
CREATE OR REPLACE VIEW control_plane_commands AS FROM iceberg_scan('s3://look/control_plane_commands', allow_moved_paths=true);
CREATE OR REPLACE VIEW integration_uses AS FROM iceberg_scan('s3://look/integration_uses', allow_moved_paths=true);
