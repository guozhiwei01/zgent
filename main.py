"""
入口文件

职责：启动 Agent 的交互式 CLI
要点：
- asyncio.run(cli_main())
- 读取用户输入 → agent.run() → 打印回复
- 订阅 bus 事件展示工具调用状态
- quit/exit 退出，clear 清空会话
"""
