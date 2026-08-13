# 常见问题

## 如何重置管理员密码？

通过命令行执行密码重置命令：

```bash
docker compose exec app python manage.py reset_password
```

## 如何备份数据？

平台提供数据备份脚本：

```bash
./scripts/backup.sh
```

备份文件将存储在 `./backups` 目录下。
