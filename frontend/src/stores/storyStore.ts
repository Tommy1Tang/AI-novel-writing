import { create } from 'zustand';
import { storyApi, type Story } from '../api';

interface StoryStore {
  stories: Story[];
  currentStory: Story | null;
  loading: boolean;
  fetchStories: () => Promise<void>;
  fetchStory: (id: string) => Promise<void>;
  createStory: (name: string, description?: string) => Promise<Story>;
  deleteStory: (id: string) => Promise<void>;
  clearCurrentStory: () => void;
}

export const useStoryStore = create<StoryStore>((set) => ({
  stories: [],
  currentStory: null,
  loading: false,

  fetchStories: async () => {
    set({ loading: true });
    try {
      const data = await storyApi.list();
      set({ stories: data.items, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  fetchStory: async (id: string) => {
    set({ loading: true });
    try {
      const story = await storyApi.get(id);
      set({ currentStory: story, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  createStory: async (name: string, description?: string) => {
    const story = await storyApi.create({ name, description });
    set((state) => ({ stories: [...state.stories, story] }));
    return story;
  },

  deleteStory: async (id: string) => {
    await storyApi.delete(id);
    set((state) => ({
      stories: state.stories.filter((s) => s.id !== id),
      currentStory: state.currentStory?.id === id ? null : state.currentStory,
    }));
  },

  clearCurrentStory: () => {
    set({ currentStory: null });
  },
}));
