/**
 * ============================================================
 *  故事状态管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了 Zustand 状态管理库的核心用法：
 * 1. create<Type>((set) => ({...})) 创建 store
 * 2. set() 更新状态（支持直接对象或回调函数）
 * 3. async/await 处理异步 API 请求
 * 4. 数据流：Page 组件 → Store（调用方法）→ API（HTTP 请求）→ Backend（数据库操作）
 *
 * 【数据流向】
 *   React Page 组件
 *        │  调用 useStoryStore.fetchStories()
 *        ▼
 *   StoryStore (本文件, Zustand 状态管理)
 *        │  调用 storyApi.list()
 *        ▼
 *   api/index.ts (Axios HTTP 客户端)
 *        │  GET /api/stories/
 *        ▼
 *   后端 FastAPI → SQLite 数据库
 *        │  返回 JSON 数据
 *        ▼
 *   响应沿原路返回 → set({ stories: data.items }) 更新状态 → 页面自动重新渲染
 *
 * 【Zustand 模式说明】
 * - create<StoreType>((set, get) => ({...}))
 *   - set: 更新状态的函数，类似 React 的 setState
 *   - get: 获取当前状态的函数，用于读取最新的 state
 *   - 返回值是一个 React Hook（如 useStoryStore）
 * - 更新方式：
 *   - set({ key: value }) —— 直接覆盖指定字段
 *   - set((state) => ({ key: state.key + 1 })) —— 基于前一个状态更新
 * - 无需 Provider 包裹，直接在组件中调用 useStoryStore()
 */

import { create } from 'zustand';
import { storyApi, type Story } from '../api';

/**
 * StoryStore 接口定义
 * 定义了该 store 提供的所有状态字段和方法签名。
 * TypeScript 接口约束确保类型安全。
 */
interface StoryStore {
  /** 故事列表 —— 用于故事列表页面展示 */
  stories: Story[];
  /** 当前查看的故事详情 —— 用于故事详情页面 */
  currentStory: Story | null;
  /** 全局加载状态 —— API 请求期间为 true，组件可据此展示 loading 动画 */
  loading: boolean;

  /** 获取所有故事列表 → 调用 GET /api/stories/ */
  fetchStories: () => Promise<void>;
  /** 获取单个故事详情 → 调用 GET /api/stories/:id */
  fetchStory: (id: string) => Promise<void>;
  /** 创建新故事 → 调用 POST /api/stories/，成功后自动追加到本地列表 */
  createStory: (name: string, description?: string) => Promise<Story>;
  /** 更新故事信息 → 调用 PUT /api/stories/:id，同步更新列表和当前故事 */
  updateStory: (id: string, data: Partial<Story>) => Promise<void>;
  /** 删除故事 → 调用 DELETE /api/stories/:id，从本地列表移除 */
  deleteStory: (id: string) => Promise<void>;
  /** 清除当前故事（页面卸载时调用，防止数据残留） */
  clearCurrentStory: () => void;
}

/**
 * ============================================================
 *  使用 Zustand 的 create 方法创建 store
 * ============================================================
 * create<StoryStore>((set) => ({...}))
 *   - 泛型参数 StoryStore 约束返回值的类型
 *   - (set) => ({...}) 初始化状态和方法
 *
 * 注意：如果方法需要读取最新状态（如判断 currentStory.id），
 *       需要在参数中获取第二个参数 get: (set, get) => ({...})
 */
export const useStoryStore = create<StoryStore>((set) => ({
  // ============================================================
  //  初始状态
  // ============================================================
  // 这些是 store 的"初始值"，在 store 首次被使用时生效。
  // 组件通过 useStoryStore(state => state.stories) 订阅某个字段，
  // 当 set() 更新该字段时，订阅的组件自动重新渲染。
  stories: [],
  currentStory: null,
  loading: false,

  // ============================================================
  //  fetchStories —— 获取故事列表
  //  数据流：Page → fetchStories() → storyApi.list() → Backend
  // ============================================================
  fetchStories: async () => {
    // 第一步：设置 loading = true，触发组件的加载状态展示
    set({ loading: true });
    try {
      // 第二步：调用 API 层的 list 方法发送 HTTP 请求
      //   实际请求：GET /api/stories/
      //   返回数据：{ items: Story[], total: number }
      const data = await storyApi.list();
      // 第三步：用返回的数据更新 stories 状态
      //   set() 后，所有订阅 stories 的组件都会重新渲染
      set({ stories: data.items, loading: false });
    } catch (error) {
      // 第四步（异常路径）：请求失败也要取消 loading 状态
      //   错误由调用方（Page 组件）的 try-catch 处理
      set({ loading: false });
      throw error;
    }
  },

  // ============================================================
  //  fetchStory —— 获取单个故事详情
  //  数据流：Page → fetchStory(id) → storyApi.get(id) → Backend
  // ============================================================
  fetchStory: async (id: string) => {
    set({ loading: true });
    try {
      // 实际请求：GET /api/stories/{id}
      const story = await storyApi.get(id);
      // 将返回的故事存入 currentStory，供详情页展示
      set({ currentStory: story, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  // ============================================================
  //  createStory —— 创建新故事
  //  数据流：Page → createStory() → storyApi.create() → Backend
  //  成功后自动将新故事添加到本地 stories 列表
  // ============================================================
  createStory: async (name: string, description?: string) => {
    // 实际请求：POST /api/stories/
    // 请求体：{ name, description }
    // 返回值：完整 Story 对象（含服务端生成的 id、created_at 等）
    const story = await storyApi.create({ name, description });
    // 使用回调形式的 set()：基于前一个状态追加新故事
    // 这种方式比 set({ stories: [...stories, story] }) 更安全，
    // 因为使用了函数式更新，避免了闭包中捕获过期状态的问题
    set((state) => ({ stories: [...state.stories, story] }));
    return story;
  },

  // ============================================================
  //  updateStory —— 更新故事（部分更新）
  //  数据流：Page → updateStory() → storyApi.update() → Backend
  //  同步更新：currentStory 和 stories 列表中的对应项
  // ============================================================
  updateStory: async (id: string, data: Partial<Story>) => {
    // 实际请求：PUT /api/stories/{id}
    // 请求体：{ name?, description?, status?, ... }（只传需要修改的字段）
    const updated = await storyApi.update(id, data);
    // 批量更新两个状态：
    // 1. 如果 currentStory 正好是正在修改的故事，用 updated 替换
    // 2. 在 stories 列表中找出 id 匹配的项进行替换
    set((state) => ({
      currentStory:
        state.currentStory?.id === id
          ? { ...state.currentStory, ...updated }
          : state.currentStory,
      stories: state.stories.map((s) =>
        s.id === id ? { ...s, ...updated } : s
      ),
    }));
  },

  // ============================================================
  //  deleteStory —— 删除故事
  //  数据流：Page → deleteStory() → storyApi.delete() → Backend
  //  删除后自动清理本地数据
  // ============================================================
  deleteStory: async (id: string) => {
    // 实际请求：DELETE /api/stories/{id}
    await storyApi.delete(id);
    set((state) => ({
      // 从列表中移除已删除的故事
      stories: state.stories.filter((s) => s.id !== id),
      // 如果删除的正好是当前查看的故事，清除 currentStory
      currentStory: state.currentStory?.id === id ? null : state.currentStory,
    }));
  },

  // ============================================================
  //  clearCurrentStory —— 清除当前故事
  //  ⚠️ 不在 API 调用，纯粹的本地状态清理
  //  在离开故事详情页时调用，防止其他页面看到残留数据
  // ============================================================
  clearCurrentStory: () => {
    set({ currentStory: null });
  },
}));
