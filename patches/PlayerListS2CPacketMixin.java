package ru.soulsmp.soulcore.mixin;

import net.minecraft.network.packet.s2c.play.PlayerListS2CPacket;
import net.minecraft.text.Text;
import net.minecraft.text.TextColor;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Mutable;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.soulsmp.soulcore.SoulCore;

import java.util.ArrayList;
import java.util.List;

@Mixin(PlayerListS2CPacket.class)
public abstract class PlayerListS2CPacketMixin {
    @Shadow @Final @Mutable
    private List<PlayerListS2CPacket.Entry> entries;

    @Inject(method = "<init>", at = @At("TAIL"))
    private void soulcore$applyTabPrefix(CallbackInfo ci) {
        List<PlayerListS2CPacket.Entry> updated = new ArrayList<>(this.entries.size());
        for (PlayerListS2CPacket.Entry entry : this.entries) {
            Text display = entry.displayName();
            if (entry.profile() != null) {
                SoulCore.PrefixData data = SoulCore.getPrefixData(entry.profile().name());
                if (data != null) {
                    int rgb = 0xB56BFF;
                    try { rgb = Integer.parseInt(data.color.substring(1), 16); }
                    catch (Exception ignored) { }
                    final int color = rgb;
                    Text prefix = Text.literal(data.text)
                            .styled(style -> style.withColor(TextColor.fromRgb(color)));
                    display = Text.empty().append(prefix).append(Text.literal(entry.profile().name()));
                }
            }
            updated.add(new PlayerListS2CPacket.Entry(entry.profileId(), entry.profile(), entry.listed(),
                    entry.latency(), entry.gameMode(), display, entry.showHat(), entry.listOrder(), entry.chatSession()));
        }
        this.entries = updated;
    }
}
