"""RLS para ConsultaAsistente, igual que calidad.0003_rls. RequisitoSAG queda fuera: es referencia pública
común a todos los clientes (D-007)."""
from django.db import migrations

SQL = ("ALTER TABLE asistente_consultaasistente ENABLE ROW LEVEL SECURITY; "
       "ALTER TABLE asistente_consultaasistente FORCE ROW LEVEL SECURITY; "
       "CREATE POLICY aislamiento_cliente ON asistente_consultaasistente "
       "USING (cliente_id = NULLIF(current_setting('app.cliente_id', true), '')::uuid) "
       "WITH CHECK (cliente_id = NULLIF(current_setting('app.cliente_id', true), '')::uuid);")
REVERSA = ("DROP POLICY IF EXISTS aislamiento_cliente ON asistente_consultaasistente; "
           "ALTER TABLE asistente_consultaasistente NO FORCE ROW LEVEL SECURITY; "
           "ALTER TABLE asistente_consultaasistente DISABLE ROW LEVEL SECURITY;")


class Migration(migrations.Migration):
    dependencies = [('asistente', '0001_initial')]
    operations = [migrations.RunSQL(SQL, REVERSA)]
