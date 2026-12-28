package com.bottmc.itemsize;

import com.bottmc.pearlsize.PearlSize;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.AbstractSliderButton;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

import java.util.Locale;
import java.util.function.Consumer;

/** One shared configuration screen for both original C-PVP Tweaks features. */
public final class UnifiedScreen extends Screen {
    private static final int SLIDER_WIDTH = 200;
    private static final int SLIDER_HEIGHT = 20;
    private static final int PANEL_HALF_WIDTH = 112;

    public UnifiedScreen() {
        super(Component.literal("C-PVP Tweaks"));
    }

    @Override
    protected void init() {
        int left = this.width / 2 - SLIDER_WIDTH / 2;
        int centerY = this.height / 2;

        // All four controls live in this one menu. The item settings retain
        // their original ranges and config-backed static values.
        addSlider(left, centerY - 48, "Ender Pearl", PearlSize.size, 3.0f,
                value -> PearlSize.size = value);
        addSlider(left, centerY - 24, "Golden Apple", ItemSize.apple, 1.0f,
                value -> ItemSize.apple = value);
        addSlider(left, centerY, "Totem in Hand", ItemSize.totem, 1.0f,
                value -> ItemSize.totem = value);
        addSlider(left, centerY + 24, "Totem Pop", ItemSize.pop, 2.0f,
                value -> ItemSize.pop = value);

        addRenderableWidget(Button.builder(Component.literal("Reset"), button -> {
            PearlSize.size = 1.0f;
            ItemSize.apple = 1.0f;
            ItemSize.totem = 1.0f;
            ItemSize.pop = 1.0f;
            rebuildWidgets();
        }).bounds(left, centerY + 52, 98, SLIDER_HEIGHT).build());

        addRenderableWidget(Button.builder(Component.literal("Done"), button -> onClose())
                .bounds(left + 102, centerY + 52, 98, SLIDER_HEIGHT)
                .build());
    }

    private void addSlider(int x, int y, String label, float current, float max,
                           Consumer<Float> setter) {
        addRenderableWidget(new ScaleSlider(x, y, label, current, max, setter));
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor graphics, int mouseX, int mouseY,
                                   float partialTick) {
        int centerX = this.width / 2;
        int centerY = this.height / 2;
        int left = centerX - PANEL_HALF_WIDTH;
        int right = centerX + PANEL_HALF_WIDTH;

        // Dark panel with a simple cyan accent line.
        graphics.fill(left, centerY - 78, right, centerY + 78, 0xB0101010);
        graphics.fill(left, centerY - 78, right, centerY - 76, 0xFF20C8D2);

        super.extractRenderState(graphics, mouseX, mouseY, partialTick);
        graphics.centeredText(this.font, this.title, centerX, centerY - 65, 0xFFFFFFFF);
    }

    @Override
    public void removed() {
        // Save both original settings formats when the shared screen closes.
        PearlSize.save();
        ItemSize.save();
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    private static final class ScaleSlider extends AbstractSliderButton {
        private final String label;
        private final float max;
        private final Consumer<Float> setter;

        private ScaleSlider(int x, int y, String label, float current, float max,
                            Consumer<Float> setter) {
            super(x, y, SLIDER_WIDTH, SLIDER_HEIGHT, Component.empty(),
                    clamp(current / max));
            this.label = label;
            this.max = max;
            this.setter = setter;
            updateMessage();
        }

        @Override
        protected void updateMessage() {
            setMessage(Component.literal(String.format(Locale.ROOT, "%s: %.2fx",
                    this.label, rounded(this.value * this.max))));
        }

        @Override
        protected void applyValue() {
            this.setter.accept(rounded(this.value * this.max));
        }

        private static double clamp(double value) {
            return Math.max(0.0, Math.min(1.0, value));
        }

        private static float rounded(double value) {
            return Math.round(value * 100.0) / 100.0f;
        }
    }
}
