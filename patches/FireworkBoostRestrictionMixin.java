package ru.soulsmp.soulcore.mixin;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.FireworkRocketItem;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.world.World;
import net.minecraft.util.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(FireworkRocketItem.class)
public abstract class FireworkBoostRestrictionMixin {
    @Inject(method = "use", at = @At("HEAD"), cancellable = true)
    private void soulcore$denyElytraBoost(World world, PlayerEntity user, Hand hand,
                                          CallbackInfoReturnable<ActionResult> cir) {
        if (user.isGliding()
                && world.getRegistryKey().getValue().equals(Identifier.of("soulcore", "wormhole"))) {
            cir.setReturnValue(ActionResult.FAIL);
        }
    }
}
