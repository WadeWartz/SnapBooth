import { z } from "zod";

export const eventBasics = z.object({
  title: z.string().trim().min(1, "Vui lòng nhập tên sự kiện.").max(150),
  description: z.string().trim().max(2000),
});

export const layoutIds = ["single", "1x4", "2x2", "polaroid"] as const;
export const settingsSchema = eventBasics.extend({
  start_time: z.string(),
  end_time: z.string(),
  allowed_layouts: z.array(z.enum(layoutIds)).min(1, "Chọn ít nhất một bố cục."),
  countdown_sec: z.union([z.literal(3), z.literal(5), z.literal(10)]),
  is_moderated: z.boolean(),
}).refine(({ start_time, end_time }) =>
  !start_time || !end_time || new Date(start_time) < new Date(end_time),
  { path: ["end_time"], message: "Giờ kết thúc phải sau giờ bắt đầu." },
);
