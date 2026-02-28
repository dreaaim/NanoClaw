# A2UI 集成设计文档

## 概述

本文档详细介绍 NanoClaw 项目如何集成 Google 的 A2UI（Agent-to-User Interface）作为 Agent 生成的用户界面渲染引擎。A2UI 是一个开放的协议和库集，允许 Agent 生成丰富的、可更新的用户界面。通过将 A2UI 与 NanoClaw 的 AG-UI 模块集成，可以实现更丰富的界面渲染能力，支持动态表单、数据可视化、工作流仪表板等复杂 UI 场景。

### A2UI 核心特性

A2UI 专为解决 Agent 与用户界面交互的特殊需求而设计，具有以下核心特性：

**安全优先**：A2UI 采用声明式数据格式而非可执行代码，客户端维护一个“组件目录”预批准信任的 UI 组件（如 Card、Button、TextField），Agent 只能请求渲染目录中的组件。这种设计确保了即使 Agent 生成了恶意内容，也不会执行任意代码。

**LLM 友好且可增量更新**：UI 表示为带有 ID 引用的扁平组件列表，便于 LLM 增量生成，支持渐进式渲染和响应式用户体验。Agent 可以根据用户请求高效地对 UI 进行增量更改。

**框架无关和可移植**：A2UI 将 UI 结构与 UI 实现分离，Agent 发送组件树及其关联数据模型的描述，客户端负责将这些抽象描述映射到其原生组件（Web Components、React、Flutter、SwiftUI 等）。

**灵活性**：A2UI 具有开放注册模式，允许开发者将服务器端类型映射到自定义客户端实现，包括用于 legacy 内容的安全 iframe 容器。开发者可以在自定义组件逻辑中强制执行严格的沙箱策略和“信任阶梯”。

## 架构设计

### 整体架构

A2UI 集成到 NanoClaw 的架构遵循以下流程，Agent 生成的 UI 描述通过 AG-UI 协议传输，由 A2UI Renderer 解析并渲染：

```
┌─────────────────────────────────────────────────────────────────────┐
│                           Agent (LLM)                               │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Agent 生成 A2UI JSON Payload                                │   │
│  │  (组件树描述 + 数据模型)                                      │   │
│  └──────────────────────────┬──────────────────────────────────┘   │
└─────────────────────────────┼───────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     NanoClaw AG-UI Server                           │
│  ┌────────────────────┐  ┌────────────────────┐                  │
│  │  AG-UI Protocol    │  │  A2UI Encoder       │                  │
│  │  (HTTP POST + SSE) │  │  (JSON → A2UI)      │                  │
│  └─────────┬──────────┘  └─────────┬───────────┘                  │
│            │                         │                               │
│            │         ┌───────────────┴───────────────┐              │
│            │         │       Tool Integration         │              │
│            │         │  (A2UI as tool result format) │              │
│            └─────────┴───────────────────────────────┘              │
└─────────────────────────────┬───────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    A2UI Client (Frontend)                           │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  A2UI Renderer                                               │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │   │
│  │  │ Lit Renderer│  │ Web Core    │  │ Custom      │        │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘        │   │
│  └──────────────────────────┬──────────────────────────────────┘   │
│                             │                                        │
│  ┌──────────────────────────┴──────────────────────────────────┐   │
│  │  Component Catalog (预批准组件库)                             │   │
│  │  Card | Button | TextField | Slider | DatePicker | ...     │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

### 组件职责

A2UI 集成涉及以下几个关键组件，每个组件都有明确的职责边界：

**A2UI Encoder**：负责将 Agent 的响应转换为 A2UI JSON 格式。该编码器需要理解 A2UI 的组件模式，能够将结构化数据映射到 A2UI 组件树。它作为 NanoClaw 工具系统的一部分，可以将工具执行结果转换为 A2UI 格式返回给前端。

**A2UI Transport**：利用现有的 AG-UI 协议作为传输层。A2UI JSON Payload 通过 AG-UI 的消息机制发送到客户端，与现有的状态更新、工具调用等消息类型并行传输。这种设计利用了 AG-UI 的双向通信能力，同时保持了与现有系统的兼容性。

**A2UI Renderer**：前端组件，负责解析 A2UI JSON 并渲染 UI。NanoClaw 将提供基于 Lit（Web Components）的参考实现，同时支持自定义渲染器。渲染器需要维护组件目录，将抽象的组件类型映射到具体的 UI 实现。

**Component Catalog**：预批准的 UI 组件库，定义了 Agent 可以请求渲染的所有组件。组件目录是安全策略的核心，确保 Agent 无法注入恶意代码或未经授权的 UI 元素。

## A2UI 协议详解

### JSON 格式结构

A2UI 使用声明式 JSON 格式描述 UI，以下是核心数据结构：

```json
{
  "version": "0.8",
  "id": "ui-container-001",
  "type": "container",
  "layout": {
    "type": "flex",
    "direction": "vertical",
    "gap": "16px"
  },
  "children": [
    {
      "id": "header-001",
      "type": "text",
      "text": "餐厅预订",
      "variant": "headline"
    },
    {
      "id": "form-001",
      "type": "form",
      "children": [
        {
          "id": "name-field",
          "type": "text-field",
          "label": "您的姓名",
          "required": true,
          "value": ""
        },
        {
          "id": "date-field",
          "type": "date-picker",
          "label": "预订日期",
          "required": true,
          "value": ""
        },
        {
          "id": "guests-field",
          "type": "slider",
          "label": "用餐人数",
          "min": 1,
          "max": 20,
          "value": 2
        }
      ]
    },
    {
      "id": "submit-button",
      "type": "button",
      "label": "确认预订",
      "variant": "contained",
      "action": {
        "type": "submit",
        "form": "form-001"
      }
    }
  ]
}
```

### 核心组件类型

A2UI 定义了一组核心组件类型，涵盖常见的 UI 场景：

**布局组件**：Container（容器）、Row（行）、Column（列）、Grid（网格）、Flex（弹性盒）

**基础组件**：Text（文本）、Image（图片）、Icon（图标）、Divider（分割线）、Badge（徽章）

**表单组件**：TextField（文本输入）、NumberField（数字输入）、TextArea（多行文本）、Select（下拉选择）、Checkbox（复选框）、Radio（单选按钮）、Switch（开关）、Slider（滑块）、DatePicker（日期选择器）、TimePicker（时间选择器）

**交互组件**：Button（按钮）、Link（链接）、Chip（标签）、Menu（菜单）、Tooltip（提示）

**反馈组件**：Alert（警告）、Progress（进度条）、Spinner（加载中）、EmptyState（空状态）

**数据展示**：Card（卡片）、List（列表）、Table（表格）、Accordion（折叠面板）、Tabs（标签页）

### 事件处理

A2UI 支持事件驱动的交互模式，用户与 UI 的交互通过事件回传给 Agent：

```json
{
  "id": "submit-button",
  "type": "button",
  "label": "提交",
  "action": {
    "type": "event",
    "event": "form_submit",
    "data": {
      "form_id": "form-001"
    }
  }
}
```

事件通过 AG-UI 协议传回服务器，触发 Agent 的处理逻辑，实现完整的交互闭环。

## 集成实现

### 后端实现

#### A2UI 工具定义

在 NanoClaw 中，A2UI 通过工具机制集成，Agent 可以调用工具生成 A2UI 界面：

```python
from typing import Annotated, List, Optional
from dataclasses import dataclass
import json
from nanoclaw.tools import tool

@dataclass
class A2UIComponent:
    version: str = "0.8"
    id: str
    type: str
    layout: Optional[dict] = None
    children: Optional[List['A2UIComponent']] = None
    properties: Optional[dict] = None

@tool(
    name="render_a2ui",
    description="生成 A2UI 格式的用户界面"
)
def render_a2ui(
    components: Annotated[List[dict], Field(description="A2UI 组件列表")],
    layout: Annotated[Optional[dict], Field(description="布局配置")] = None,
    title: Annotated[Optional[str], Field(description="界面标题")] = None
) -> str:
    """生成 A2UI JSON 格式的界面描述"""
    
    root_component = {
        "version": "0.8",
        "id": f"ui-{uuid.uuid4().hex[:8]}",
        "type": "container",
        "layout": layout or {"type": "flex", "direction": "vertical", "gap": "16px"},
        "children": components
    }
    
    if title:
        root_component["children"].insert(0, {
            "id": f"title-{uuid.uuid4().hex[:6]}",
            "type": "text",
            "text": title,
            "variant": "headline"
        })
    
    return json.dumps(root_component, ensure_ascii=False)
```

#### A2UI 编码器服务

提供专门的编码器服务，将复杂数据结构转换为 A2UI 格式：

```python
from typing import Any, Dict, List, Union
import json

class A2UIEncoder:
    """A2UI 编码器：将数据转换为 A2UI 格式"""
    
    COMPONENT_MAP = {
        str: "text-field",
        int: "number-field",
        float: "slider",
        bool: "switch",
        list: "list",
        dict: "card"
    }
    
    def __init__(self, component_catalog: Dict[str, dict]):
        self.component_catalog = component_catalog
    
    def encode_form(
        self,
        fields: List[Dict[str, Any]],
        title: str = None,
        submit_action: str = None
    ) -> Dict[str, Any]:
        """将字段列表编码为 A2UI 表单"""
        
        children = []
        
        if title:
            children.append({
                "id": f"title-{uuid.uuid4().hex[:6]}",
                "type": "text",
                "text": title,
                "variant": "headline"
            })
        
        for field in fields:
            field_id = field.get("id", f"field-{uuid.uuid4().hex[:6]}")
            field_type = field.get("type", self.COMPONENT_MAP.get(type(field.get("value")), "text-field"))
            
            component = {
                "id": field_id,
                "type": field_type,
                "label": field.get("label", field.get("name", "")),
                "required": field.get("required", False),
                "placeholder": field.get("placeholder", ""),
            }
            
            if field_type == "slider":
                component["min"] = field.get("min", 0)
                component["max"] = field.get("max", 100)
                component["value"] = field.get("value", 0)
            elif field_type == "select":
                component["options"] = field.get("options", [])
                component["value"] = field.get("value", "")
            
            children.append(component)
        
        if submit_action:
            children.append({
                "id": f"submit-{uuid.uuid4().hex[:6]}",
                "type": "button",
                "label": submit_action,
                "variant": "contained",
                "action": {
                    "type": "event",
                    "event": "form_submit"
                }
            })
        
        return {
            "version": "0.8",
            "id": f"form-{uuid.uuid4().hex[:8]}",
            "type": "container",
            "layout": {"type": "flex", "direction": "vertical", "gap": "16px"},
            "children": children
        }
    
    def encode_card(
        self,
        title: str,
        content: Union[str, List[Dict]],
        actions: List[Dict] = None
    ) -> Dict[str, Any]:
        """将数据编码为 A2UI 卡片"""
        
        children = [{
            "id": f"card-title-{uuid.uuid4().hex[:6]}",
            "type": "text",
            "text": title,
            "variant": "title"
        }]
        
        if isinstance(content, str):
            children.append({
                "id": f"card-content-{uuid.uuid4().hex[:6]}",
                "type": "text",
                "text": content
            })
        else:
            for item in content:
                children.append({
                    "id": f"card-item-{uuid.uuid4().hex[:6]}",
                    "type": "text",
                    "text": str(item)
                })
        
        if actions:
            action_children = []
            for action in actions:
                action_children.append({
                    "id": f"card-action-{uuid.uuid4().hex[:6]}",
                    "type": "button",
                    "label": action.get("label", "操作"),
                    "variant": "outlined",
                    "action": {
                        "type": "event",
                        "event": action.get("event", "default_action")
                    }
                })
            children.append({
                "id": f"card-actions-{uuid.uuid4().hex[:6]}",
                "type": "container",
                "layout": {"type": "flex", "gap": "8px"},
                "children": action_children
            })
        
        return {
            "version": "0.8",
            "id": f"card-{uuid.uuid4().hex[:8]}",
            "type": "card",
            "children": children
        }
    
    def encode_list(
        self,
        items: List[Any],
        item_template: Dict = None,
        on_select: str = None
    ) -> Dict[str, Any]:
        """将列表数据编码为 A2UI 列表"""
        
        children = []
        for i, item in enumerate(items):
            item_id = f"list-item-{uuid.uuid4().hex[:6]}-{i}"
            
            if isinstance(item, dict):
                children.append({
                    "id": item_id,
                    "type": "card",
                    "children": [
                        {
                            "id": f"{item_id}-title",
                            "type": "text",
                            "text": item.get("title", item.get("name", str(item))),
                            "variant": "subtitle"
                        },
                        {
                            "id": f"{item_id}-content",
                            "type": "text",
                            "text": item.get("description", item.get("content", ""))
                        }
                    ]
                })
            else:
                children.append({
                    "id": item_id,
                    "type": "text",
                    "text": str(item)
                })
        
        return {
            "version": "0.8",
            "id": f"list-{uuid.uuid4().hex[:8]}",
            "type": "list",
            "children": children
        }
```

### 前端实现

#### Lit Renderer 参考实现

A2UI 提供基于 Lit 的参考渲染器，NanoClaw 可以直接使用或基于此定制：

```javascript
// a2ui-renderer.ts
import { LitElement, html, css } from 'lit';
import { customElement, property } from 'lit/decorators.js';

@customElement('a2ui-renderer')
export class A2UIRenderer extends LitElement {
  static styles = css`
    :host {
      display: block;
      font-family: system-ui, -apple-system, sans-serif;
    }
    
    .container {
      display: flex;
      flex-direction: column;
      gap: 16px;
      padding: 16px;
    }
    
    .container.horizontal {
      flex-direction: row;
    }
    
    .card {
      border: 1px solid #e0e0e0;
      border-radius: 8px;
      padding: 16px;
      background: white;
      box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .text-field {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    
    .text-field label {
      font-size: 14px;
      font-weight: 500;
      color: #333;
    }
    
    .text-field input {
      padding: 8px 12px;
      border: 1px solid #ccc;
      border-radius: 4px;
      font-size: 14px;
    }
    
    .button {
      padding: 8px 16px;
      border: none;
      border-radius: 4px;
      font-size: 14px;
      cursor: pointer;
      transition: background-color 0.2s;
    }
    
    .button.contained {
      background: #1976d2;
      color: white;
    }
    
    .button.outlined {
      border: 1px solid #1976d2;
      color: #1976d2;
      background: transparent;
    }
    
    .slider {
      width: 100%;
    }
  `;

  @property({ type: Object }) a2uiData = {};

  render() {
    if (!this.a2uiData) return html``;
    return this.renderComponent(this.a2uiData);
  }

  renderComponent(component) {
    if (!component) return html``;
    
    switch (component.type) {
      case 'container':
        return this.renderContainer(component);
      case 'card':
        return this.renderCard(component);
      case 'text':
        return this.renderText(component);
      case 'text-field':
        return this.renderTextField(component);
      case 'number-field':
        return this.renderNumberField(component);
      case 'button':
        return this.renderButton(component);
      case 'slider':
        return this.renderSlider(component);
      case 'list':
        return this.renderList(component);
      case 'form':
        return this.renderForm(component);
      default:
        return html`<div>Unknown component: ${component.type}</div>`;
    }
  }

  renderContainer(component) {
    const isHorizontal = component.layout?.direction === 'row';
    return html`
      <div class="container ${isHorizontal ? 'horizontal' : ''}">
        ${(component.children || []).map(child => this.renderComponent(child))}
      </div>
    `;
  }

  renderCard(component) {
    return html`
      <div class="card">
        ${(component.children || []).map(child => this.renderComponent(child))}
      </div>
    `;
  }

  renderText(component) {
    const variant = component.variant || 'body';
    return html`
      <div class="text text-${variant}">${component.text}</div>
    `;
  }

  renderTextField(component) {
    return html`
      <div class="text-field">
        <label>${component.label}${component.required ? ' *' : ''}</label>
        <input 
          type="text" 
          placeholder="${component.placeholder || ''}"
          .value="${component.value || ''}"
          @input="${this.handleInput}"
        />
      </div>
    `;
  }

  renderNumberField(component) {
    return html`
      <div class="text-field">
        <label>${component.label}${component.required ? ' *' : ''}</label>
        <input 
          type="number" 
          .value="${component.value || 0}"
          @input="${this.handleInput}"
        />
      </div>
    `;
  }

  renderButton(component) {
    return html`
      <button 
        class="button ${component.variant || 'contained'}"
        @click="${this.handleAction}"
      >
        ${component.label}
      </button>
    `;
  }

  renderSlider(component) {
    return html`
      <div class="text-field">
        <label>${component.label}: ${component.value}</label>
        <input 
          type="range" 
          class="slider"
          min="${component.min || 0}"
          max="${component.max || 100}"
          .value="${component.value || 0}"
          @input="${this.handleSliderChange}"
        />
      </div>
    `;
  }

  renderList(component) {
    return html`
      <div class="list">
        ${(component.children || []).map(child => this.renderComponent(child))}
      </div>
    `;
  }

  renderForm(component) {
    return html`
      <form @submit="${this.handleFormSubmit}">
        ${(component.children || []).map(child => this.renderComponent(child))}
      </form>
    `;
  }

  handleInput(e) {
    const event = new CustomEvent('a2ui-input', {
      detail: { value: e.target.value },
      bubbles: true,
      composed: true
    });
    this.dispatchEvent(event);
  }

  handleSliderChange(e) {
    const event = new CustomEvent('a2ui-change', {
      detail: { value: parseInt(e.target.value) },
      bubbles: true,
      composed: true
    });
    this.dispatchEvent(event);
  }

  handleAction(e) {
    const event = new CustomEvent('a2ui-action', {
      detail: { action: e.target.component.action },
      bubbles: true,
      composed: true
    });
    this.dispatchEvent(event);
  }

  handleFormSubmit(e) {
    e.preventDefault();
    const event = new CustomEvent('a2ui-submit', {
      detail: { formData: new FormData(e.target) },
      bubbles: true,
      composed: true
    });
    this.dispatchEvent(event);
  }
}
```

#### AG-UI 与 A2UI 集成

在前端将 AG-UI 消息与 A2UI 渲染集成：

```javascript
// agui-a2ui-client.ts
import { A2UIRenderer } from './a2ui-renderer';

class AGUIA2UIClient {
  constructor(serverUrl) {
    this.serverUrl = serverUrl;
    this.eventSource = null;
    this.a2uiRenderer = null;
  }

  async connect() {
    this.eventSource = new EventSource(`${this.serverUrl}/connect`);
    
    this.eventSource.onmessage = (event) => {
      const message = JSON.parse(event.data);
      this.handleMessage(message);
    };

    this.eventSource.onerror = (error) => {
      console.error('SSE connection error:', error);
    };
  }

  handleMessage(message) {
    switch (message.type) {
      case 'TEXT_MESSAGE':
        this.handleTextMessage(message);
        break;
      case 'A2UI_RENDER':
        this.handleA2UIRender(message);
        break;
      case 'TOOL_CALL':
        this.handleToolCall(message);
        break;
      case 'STATE_SNAPSHOT':
      case 'STATE_DELTA':
        this.handleStateUpdate(message);
        break;
    }
  }

  handleA2UIRender(message) {
    const container = document.getElementById('a2ui-container');
    
    if (!this.a2uiRenderer) {
      this.a2uiRenderer = new A2UIRenderer();
      container.appendChild(this.a2uiRenderer);
    }
    
    this.a2uiRenderer.a2uiData = message.payload.a2ui;
    this.a2uiRenderer.requestUpdate();
  }

  handleToolCall(message) {
    const toolName = message.payload.name;
    const toolArgs = message.payload.arguments;
    
    if (toolName === 'render_a2ui') {
      const a2uiData = JSON.parse(toolArgs);
      this.handleA2UIRender({
        type: 'A2UI_RENDER',
        payload: { a2ui: a2uiData }
      });
    }
  }

  handleStateUpdate(message) {
    // 处理状态更新
  }

  async sendMessage(content) {
    const response = await fetch(`${this.serverUrl}/message`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        type: 'TEXT_MESSAGE',
        content
      })
    });
    
    return response.json();
  }

  async sendA2UIAction(action, data) {
    const response = await fetch(`${this.serverUrl}/message`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        type: 'A2UI_ACTION',
        action,
        data
      })
    });
    
    return response.json();
  }

  disconnect() {
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
  }
}
```

### 与 AG-UI 协议集成

A2UI 通过扩展 AG-UI 消息协议进行传输，定义了以下消息类型：

#### 服务端消息

```python
# A2UI 渲染消息
{
    "type": "A2UI_RENDER",
    "id": "msg-001",
    "timestamp": "2024-01-01T10:00:00Z",
    "payload": {
        "a2ui": { /* A2UI JSON */ },
        "update_mode": "replace"  # replace, append, update
    }
}

# A2UI 组件事件
{
    "type": "A2UI_EVENT",
    "id": "msg-002",
    "timestamp": "2024-01-01T10:00:01Z",
    "payload": {
        "component_id": "button-001",
        "event": "click",
        "data": {}
    }
}
```

#### 客户端消息

```python
# A2UI 动作提交
{
    "type": "A2UI_ACTION",
    "id": "msg-003",
    "timestamp": "2024-01-01T10:00:02Z",
    "payload": {
        "action": "form_submit",
        "component_id": "form-001",
        "data": {
            "name": "张三",
            "date": "2024-01-15",
            "guests": 3
        }
    }
}

# A2UI 输入更新
{
    "type": "A2UI_INPUT",
    "id": "msg-004",
    "timestamp": "2024-01-01T10:00:03Z",
    "payload": {
        "component_id": "name-field",
        "value": "张三"
    }
}
```

## 使用示例

### 动态表单生成

Agent 可以根据用户需求动态生成表单界面：

```python
from nanoclaw.tools import tool
from nanoclaw.a2ui import A2UIEncoder

encoder = A2UIEncoder(component_catalog={})

@tool(name="create_booking_form", description="创建预订表单")
def create_booking_form(
    fields: list,
    title: str = "预订表单",
    submit_label: str = "提交"
) -> str:
    """创建预订表单界面"""
    
    a2ui_form = encoder.encode_form(
        fields=[
            {"name": "name", "label": "姓名", "type": "text-field", "required": True},
            {"name": "email", "label": "邮箱", "type": "text-field", "required": True},
            {"name": "date", "label": "日期", "type": "date-picker", "required": True},
            {"name": "guests", "label": "人数", "type": "slider", "min": 1, "max": 20, "value": 2},
            {"name": "requests", "label": "特殊要求", "type": "text-area", "required": False}
        ],
        title=title,
        submit_action=submit_label
    )
    
    return a2ui_form
```

### 数据展示卡片

Agent 可以将数据转换为美观的卡片展示：

```python
@tool(name="display_data_card", description="展示数据卡片")
def display_data_card(
    title: str,
    items: list,
    actions: list = None
) -> str:
    """创建数据展示卡片"""
    
    card = encoder.encode_card(
        title=title,
        content=items,
        actions=actions
    )
    
    return json.dumps(card)
```

### 列表展示

将查询结果以列表形式展示：

```python
@tool(name="display_list", description="展示列表数据")
def display_list(
    items: list,
    on_select_event: str = "item_selected"
) -> str:
    """创建列表展示"""
    
    a2ui_list = encoder.encode_list(
        items=items,
        on_select=on_select_event
    )
    
    return json.dumps(a2ui_list)
```

## 安全考虑

### 组件目录管理

A2UI 的安全模型基于组件目录，Agent 只能请求渲染目录中注册的组件。组件目录配置示例：

```python
COMPONENT_CATALOG = {
    "text": {
        "allowed": True,
        "allowed_variants": ["headline", "title", "subtitle", "body", "caption"]
    },
    "text-field": {
        "allowed": True,
        "max_length": 1000,
        "allowed_types": ["text", "email", "password", "number"]
    },
    "button": {
        "allowed": True,
        "allowed_variants": ["contained", "outlined", "text"]
    },
    "card": {
        "allowed": True,
        "max_children": 20
    },
    "script": {
        "allowed": False,
        "reason": "不允许执行脚本"
    },
    "iframe": {
        "allowed": False,
        "reason": "不允许 iframe"
    }
}
```

### 输入验证

所有来自 A2UI 客户端的事件都需要进行验证：

```python
from pydantic import BaseModel, validator

class A2UIAction(BaseModel):
    action: str
    component_id: str
    data: dict = {}
    
    @validator('action')
    def validate_action(cls, v):
        allowed_actions = {
            'form_submit', 'button_click', 'item_select',
            'input_change', 'date_change', 'slider_change'
        }
        if v not in allowed_actions:
            raise ValueError(f'不支持的操作: {v}')
        return v
```

### 内容安全策略

前端渲染器应实现内容安全策略：

```javascript
// 在 HTML 中设置 CSP
<meta http-equiv="Content-Security-Policy" 
      content="default-src 'self'; 
               script-src 'self'; 
               style-src 'self' 'unsafe-inline'; 
               img-src 'self' data: https:;">
```

## 性能优化

### 增量更新

A2UI 支持增量更新，避免全量渲染：

```python
@tool(name="update_a2ui", description="增量更新 A2UI 界面")
def update_a2ui(
    component_id: str,
    updates: dict,
    mode: str = "replace"  # replace, merge, remove
) -> str:
    """增量更新指定组件"""
    
    update_payload = {
        "type": "A2UI_UPDATE",
        "target_id": component_id,
        "updates": updates,
        "mode": mode
    }
    
    return json.dumps(update_payload)
```

### 虚拟列表

对于大量数据的列表，使用虚拟列表优化性能：

```javascript
// 在渲染器中实现虚拟列表
renderList(component) {
  const visibleItems = component.children.slice(0, 50);
  return html`
    <virtual-list .items="${component.children}">
      ${visibleItems.map(item => this.renderComponent(item))}
    </virtual-list>
  `;
}
```

## 依赖项

A2UI 集成需要以下依赖：

| 依赖 | 版本 | 用途 |
|------|------|------|
| a2ui-core | 0.8+ | A2UI 核心库 |
| lit | 3.0+ | Web Components 框架 |
| @lit/context | 2.0+ | 上下文管理 |

前端构建依赖：

| 依赖 | 版本 | 用途 |
|------|------|------|
| typescript | 5.0+ | TypeScript 支持 |
| vite | 5.0+ | 构建工具 |
| @open-wc/testing | 4.0+ | 单元测试 |

## 相关文档

- [AG-UI 集成文档](./AG_UI_INTEGRATION.md)
- [设计文档](./DESIGN.md)
- [TODO](./TODO.md)
- [Google A2UI 官方仓库](https://github.com/google/A2UI)
