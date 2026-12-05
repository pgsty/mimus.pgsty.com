-- Run as one batch on the deployment login's TDS connection with IMPLICIT_TRANSACTIONS OFF.
-- The PG administrator must configure the database key before deployment.
IF @@TRANCOUNT <> 0 OR (2 & @@OPTIONS) = 2
BEGIN
    RAISERROR ('This deployment requires IMPLICIT_TRANSACTIONS OFF and no open transaction.', 16, 1);
    RETURN;
END;
BEGIN TRY
    BEGIN TRANSACTION;
    SELECT pg_catalog.set_config('default_table_access_method', 'tde_heap', 'true');
    CREATE TABLE dbo.chosen (
        id int PRIMARY KEY,
        tag varchar(100) NOT NULL UNIQUE,
        body varchar(max)
    );

    DECLARE @members int, @encrypted int, @table int, @pk int, @idx int,
            @toast int, @toast_idx int;
    WITH roots AS (
        SELECT c.oid AS root_oid, c.reltoastrelid AS toast_oid
        FROM sys.tables t JOIN sys.schemas s ON t.schema_id = s.schema_id
        JOIN pg_catalog.pg_class c ON c.oid = t.object_id
        WHERE s.name = 'dbo' AND t.name = 'chosen'
    ), members AS (
        SELECT 'table' AS kind, root_oid AS rel_id FROM roots
        UNION ALL SELECT 'toast', toast_oid FROM roots WHERE toast_oid <> 0
        UNION ALL SELECT CASE WHEN i.indrelid = r.toast_oid THEN 'toast_index'
                              WHEN i.indisprimary = 'true' THEN 'pk'
                              WHEN i.indisunique = 'true' THEN 'unique_index'
                              ELSE 'index' END, i.indexrelid
        FROM roots r JOIN pg_catalog.pg_index i ON i.indrelid IN (r.root_oid, r.toast_oid)
    )
    SELECT @members = COUNT(*),
           @encrypted = SUM(CASE WHEN [public].pg_tde_is_encrypted(rel_id) = 'true' THEN 1 ELSE 0 END),
           @table = SUM(CASE WHEN kind = 'table' THEN 1 ELSE 0 END),
           @pk = SUM(CASE WHEN kind = 'pk' THEN 1 ELSE 0 END),
           @idx = SUM(CASE WHEN kind = 'unique_index' THEN 1 ELSE 0 END),
           @toast = SUM(CASE WHEN kind = 'toast' THEN 1 ELSE 0 END),
           @toast_idx = SUM(CASE WHEN kind = 'toast_index' THEN 1 ELSE 0 END)
    FROM members;
    IF @members <> 5 OR @encrypted <> 5 OR @table <> 1 OR @pk <> 1 OR @idx <> 1
       OR @toast <> 1 OR @toast_idx <> 1
        THROW 51001, 'Encrypted storage or a required index is missing.', 1;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
